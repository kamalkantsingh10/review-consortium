from collections import Counter

import pytest

from conftest import new_app
from consortium.core import boards, pool, wording
from consortium.core.errors import ConsortiumError
from consortium.core.personas import generate
from consortium.core.pool import ModelDef


def test_512_personas_balanced_and_identical_for_a_seed():
    a, b = generate(1), generate(1)
    assert [p.card for p in a] == [p.card for p in b]
    assert len(a) == 512
    assert set(Counter((p.profile, p.nars) for p in a).values()) == {8}
    assert set(Counter(p.age_band for p in a).values()) == {128}
    assert set(Counter(p.gender for p in a).values()) == {256}
    assert set(Counter(p.cultural_region for p in a).values()) == {64}
    assert max(Counter(p.robot_experience for p in a).values()) - min(Counter(p.robot_experience for p in a).values()) <= 2
    assert "4-7" not in {p.age_band for p in a}
    assert generate(2)[0].card != a[0].card or generate(2)[5].card != a[5].card


def test_every_persona_is_a_separate_person():
    people = generate(1)
    assert [p.index for p in people] == list(range(512))
    for profile in {p.profile for p in people}:
        mine = [p for p in people if p.profile == profile]
        assert len(mine) == 16 and Counter(p.nars for p in mine) == {"low": 8, "high": 8}
        assert set(Counter(p.cultural_region for p in mine).values()) == {2}
        assert set(Counter(p.age_band for p in mine).values()) == {4}
        assert set(Counter(p.gender for p in mine).values()) == {8}
    # attitude is not tied to the other attributes: no reviewer is "the same person" as its neighbour
    same = sum(1 for a, b in zip(people[::2], people[1::2], strict=True)
               if (a.age_band, a.gender, a.cultural_region, a.robot_experience) == (b.age_band, b.gender, b.cultural_region, b.robot_experience))
    assert same < 16
    assert not hasattr(people[0], "partner_index")


def test_child_cards_use_child_wording_only_for_8_to_12():
    for p in generate(1):
        child = wording.CHILD["openness"][p.profile[0]] in p.card
        assert child == (p.age_band == "8-12")
        assert p.card.count("\n") == 6  # demographic line, five traits, attitude


def test_models_assigned_evenly_and_version_is_stable():
    p = pool.build()
    assert p.version == pool.build().version and len(p.version) == 12
    assert set(Counter(r.model_id for r in p.reviewers).values()) == {128}
    assert set(Counter((r.profile, r.nars, r.model_id) for r in p.reviewers).values()) == {2}
    assert [r.id for r in p.reviewers][:2] == ["r001", "r002"] and p.reviewers[-1].id == "r512"
    assert "partner" not in p.reviewers[0].model_dump()
    assert p.reviewer("r000") is None and p.reviewer("r513") is None and p.reviewer("x") is None and p.reviewer("r1") is None


def test_balanced_set_is_64_two_per_profile_16_per_model():
    p = pool.build()
    b = [r for r in p.reviewers if r.balanced_set]
    bal = boards.balance(b)
    assert bal["size"] == 64 and "matched_pairs" not in bal
    assert set(bal["gender"].values()) == {32} and max(bal["age_band"].values()) - min(bal["age_band"].values()) <= 2
    assert set(Counter((r.model_id, r.nars) for r in b).values()) == {8}
    assert set(Counter(r.profile for r in b).values()) == {2}
    assert set(bal["model_id"].values()) == {16} and set(bal["nars"].values()) == {32}
    assert len({r.profile for r in b}) == 32


def test_seven_models_share_the_pool_to_within_one_seat():
    models = [ModelDef(id=f"m{i}", family=f"f{i}", provider="fake", model=f"fake/{i}") for i in range(1, 8)]
    p = pool.build(models=models)
    assert p.version == pool.build(models=models).version
    per = Counter(r.model_id for r in p.reviewers)
    assert len(per) == 7 and sum(per.values()) == 512 and set(per.values()) == {73, 74}
    for nars in ("low", "high"):
        halves = Counter(r.model_id for r in p.reviewers if r.nars == nars)
        assert max(halves.values()) - min(halves.values()) <= 1
    groups = Counter((r.profile, r.nars, r.model_id) for r in p.reviewers)
    assert len(groups) == 32 * 2 * 7 and set(groups.values()) == {1, 2}  # every group of 8 holds every Model
    b = [r for r in p.reviewers if r.balanced_set]
    assert len(b) == 64 and set(Counter(r.profile for r in b).values()) == {2}
    assert set(Counter(r.model_id for r in b).values()) == {9, 10}
    assert set(Counter((r.model_id, r.nars) for r in b).values()) <= {4, 5}
    assert set(Counter(r.nars for r in b).values()) == {32}


def test_version_changes_with_models_and_aliases_are_refused():
    base = pool.build()
    other = pool.build(models=[ModelDef(id="m1", family="f", provider="fake", model="fake/one")])
    assert other.version != base.version and {r.model_id for r in other.reviewers} == {"m1"}
    for bad in ("~google/gemini-latest", "openrouter/auto"):
        with pytest.raises(ConsortiumError) as e:
            pool.build(models=[ModelDef(id="m1", family="f", provider="openrouter", model=bad)])
        assert e.value.code == "model_alias"
    with pytest.raises(ConsortiumError) as e:
        pool.build(models=[ModelDef(id=f"m{i}", family="f", provider="fake", model=f"fake/{i}") for i in range(9)])
    assert e.value.code == "models_too_many"
    with pytest.raises(ConsortiumError) as e:
        pool.build(models=[ModelDef(id="m1", family="f", provider="fake", model="a/b")] * 2)
    assert e.value.code == "model_id_duplicate"
    with pytest.raises(ConsortiumError):
        pool.build(models=[])


def test_first_launch_builds_the_pool_and_later_launches_reuse_it(home):
    app = new_app(home)
    v = app.pool.version
    assert home.has_pool(v) and home.get("current_pool") == v
    before = (home.pool_dir(v) / "pool.json").read_bytes()
    again = new_app(home)
    assert again.pool.version == v and (home.pool_dir(v) / "pool.json").read_bytes() == before


def test_build_pool_same_inputs_changes_nothing_new_inputs_publish(app, home):
    v = app.pool.version
    out = app.build_pool()
    assert out == {"pool_version": v, "published": False, "note": out["note"]}
    out = app.build_pool(seed=7)
    assert out["published"] and out["pool_version"] != v and app.pool.version == out["pool_version"]
    assert home.has_pool(v), "the old version is kept"
    with pytest.raises(ConsortiumError) as e:
        app.build_pool(models=[{"id": "m1"}])
    assert e.value.code == "models_invalid"
    with pytest.raises(ConsortiumError) as e:
        app.build_pool(models=[{"id": "m1", "family": "x", "provider": "openrouter", "model": "~x/latest"}])
    assert e.value.code == "model_alias"
    assert len(home.pool_builds()) >= 3


def test_reviewer_list_is_text_one_line_each_and_stable(app):
    out = app.get_reviewer_list()
    lines = [x for x in out["text"].splitlines() if not x.startswith("#")]
    assert lines[0] == boards.LIST_HEADER and len(lines) == 513
    assert lines[1].split("\t")[0] == "r001" and lines[2].split("\t")[0] == "r002" and "partner" not in lines[0]
    assert out["text"] == app.get_reviewer_list()["text"]
    assert open(out["path"]).read() == out["text"]
    assert len(out["balanced_set"]) == 64 and sum(x.split("\t")[9] == "yes" for x in lines[1:]) == 64
    assert "You are" not in out["text"], "the list holds attributes, not cards"


def test_describe_pool(app):
    d = app.describe_pool()
    assert d["size"] == 512 and len(d["models"]) == 4 and all(m["reviewers"] == 128 for m in d["models"])
    assert d["models"][0]["spread"]["nars"] == {"high": 64, "low": 64}
    assert d["wording"]["child_wording_approved"] is False
    assert "fake" in d["models_mode"]


def test_a_pool_built_by_older_persona_rules_is_replaced_at_launch(home):
    import json
    app = new_app(home)
    v = app.pool.version
    path = home.pool_dir(v) / "pool.json"
    data = json.loads(path.read_text())
    data["reviewers"][0]["card"] = "an older card"  # as if the generator had changed since
    data["version"] = "0ld0ld0ld0ld"
    home.pool_dir("0ld0ld0ld0ld").mkdir(parents=True)
    (home.pool_dir("0ld0ld0ld0ld") / "pool.json").write_text(json.dumps(data))
    home.set("current_pool", "0ld0ld0ld0ld")
    again = new_app(home)
    assert again.pool.version == v and again.pool.reviewers[0].card != "an older card"
    assert home.get("current_pool") == v and home.has_pool("0ld0ld0ld0ld"), "the old version is kept on disk"
    assert "rebuilt" in home.pool_builds()[-1]["note"]
