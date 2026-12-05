"""The Reviewer list and Board balance (AD-10). Pure."""

from __future__ import annotations

from collections import Counter

from consortium.core.pool import Pool, Reviewer

LIST_HEADER = "id\tpartner\tmodel\tfamily\tage_band\tgender\tcultural_region\trobot_experience\tbig_five_OCEAN\tnars\tbalanced_64\tcalibration"


def reviewer_list(pool: Pool, calibration: dict[str, dict[str, str]] | None = None) -> str:
    """The whole Pool as text: one line per Reviewer. The only renderer of the list.

    `calibration` maps model id -> {cue: status}.
    """
    calibration = calibration or {}
    fam = {m.id: m.family for m in pool.models}
    lines = [
        f"# Review Consortium reviewer list. Pool version {pool.version}. {len(pool.reviewers)} reviewers.",
        "# One reviewer per line, tab-separated. big_five_OCEAN is H (high) or L (low) for Openness,",
        "# Conscientiousness, Extraversion, Agreeableness, Neuroticism. nars is attitude to robots:",
        "# low = at ease, high = uneasy. partner is the same person with the other nars band.",
        "# balanced_64 = yes marks a ready-made balanced board of 64 (add all of them to use it).",
        "# calibration lists cue=status for the reviewer's model, or '-' when nothing was checked.",
        LIST_HEADER,
    ]
    for r in pool.reviewers:
        cal = calibration.get(r.model_id) or {}
        cal_txt = ",".join(f"{c}={s}" for c, s in sorted(cal.items())) or "-"
        lines.append("\t".join([
            r.id, r.partner, r.model_id, fam[r.model_id], r.age_band, r.gender, r.cultural_region,
            r.robot_experience, r.profile, r.nars, "yes" if r.balanced_set else "no", cal_txt]))
    return "\n".join(lines) + "\n"


def balance(reviewers: list[Reviewer]) -> dict:
    """Counts per Model and attribute, and what is uneven."""
    out: dict = {"size": len(reviewers)}
    ids = {r.id for r in reviewers}
    for field in ("model_id", "nars", "age_band", "gender", "cultural_region", "robot_experience"):
        out[field] = dict(sorted(Counter(getattr(r, field) for r in reviewers).items()))
    out["matched_pairs"] = sum(1 for r in reviewers if r.partner in ids) // 2
    out["without_partner"] = sorted(r.id for r in reviewers if r.partner not in ids)
    uneven = [f for f in ("model_id", "nars", "age_band", "gender") if len(set(out[f].values())) > 1]
    out["uneven"] = uneven
    return out
