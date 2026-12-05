"""Pool: Reviewers = Persona x one fixed Model (FR-5), and the version hash (AD-9). Pure."""

from __future__ import annotations

from pydantic import BaseModel, Field

from consortium.core import personas as P
from consortium.core import wording
from consortium.core.errors import ConsortiumError
from consortium.core.util import canonical, rng, sha256

ALIAS_PREFIXES = ("~", "openrouter/")
BALANCED_SET_SIZE = 64


class ModelDef(BaseModel):
    id: str  # m1..m4
    family: str
    provider: str  # "openrouter" | "fake"
    model: str  # exact, non-alias model ID
    upstream: str | None = None  # pinned upstream provider on OpenRouter
    temperature: float = 0.7
    # Room for a Model that thinks before it answers: thinking counts against this limit.
    max_output_tokens: int = 3000
    reasoning_effort: str | None = "low"  # sent as OpenRouter's reasoning.effort; None sends nothing
    max_clip_seconds: float = 120.0
    max_inline_bytes: int = 7_000_000  # raw bytes of all Clips of one Trial together
    tokens_per_second: float = 300.0  # for the offline estimate only
    usd_per_mtok_in: float = 0.0
    usd_per_mtok_out: float = 0.0

    def signature(self) -> str:
        """What calibration is stamped with: who answers and with which settings."""
        return sha256(canonical({k: getattr(self, k) for k in
                                 ("provider", "model", "upstream", "temperature", "max_output_tokens", "reasoning_effort")}))[:16]


class Reviewer(BaseModel):
    id: str  # r001..r512
    partner: str
    profile: str
    replicate: int
    nars: str
    age_band: str
    gender: str
    cultural_region: str
    robot_experience: str
    model_id: str
    card: str
    balanced_set: bool = False

    def attributes(self) -> dict[str, str]:
        return {"profile": self.profile, "nars": self.nars, "age_band": self.age_band, "gender": self.gender,
                "cultural_region": self.cultural_region, "robot_experience": self.robot_experience}


class Pool(BaseModel):
    version: str = ""
    seed: int
    wording_version: str
    models: list[ModelDef]
    reviewers: list[Reviewer] = Field(default_factory=list)

    def model(self, model_id: str) -> ModelDef:
        return next(m for m in self.models if m.id == model_id)

    def reviewer(self, rid: str) -> Reviewer | None:
        i = int(rid[1:]) - 1 if rid[:1] == "r" and rid[1:].isdigit() else -1
        return self.reviewers[i] if 0 <= i < len(self.reviewers) and self.reviewers[i].id == rid else None


# The four candidate families (PRD section 10). Prices are OpenRouter listings of 2026-12-05.
DEFAULT_MODELS = [
    ModelDef(id="m1", family="gemini", provider="openrouter", model="google/gemini-4-hydrogen",
             upstream="google-ai-studio", usd_per_mtok_in=1.50, usd_per_mtok_out=7.50),
    ModelDef(id="m2", family="qwen", provider="openrouter", model="qwen/qwen3.8-omni-flash",
             upstream="alibaba", usd_per_mtok_in=0.15, usd_per_mtok_out=0.47),
    ModelDef(id="m3", family="mimo", provider="openrouter", model="xiaomi/mimo-v2.6-pro",
             upstream=None, usd_per_mtok_in=0.43, usd_per_mtok_out=0.87),
    ModelDef(id="m4", family="muse", provider="openrouter", model="meta/muse-wonder",
             upstream=None, usd_per_mtok_in=4.0, usd_per_mtok_out=20.0),
]


def check_models(models: list[ModelDef]) -> None:
    if not models:
        raise ConsortiumError("models_missing", "a Pool needs at least one Model", "give 1, 2, 4 or 8 Models")
    if P.REPLICATES % len(models):
        raise ConsortiumError("models_unbalanced", f"{len(models)} Models cannot share 8 replicates evenly",
                              "give 1, 2, 4 or 8 Models")
    if len({m.id for m in models}) != len(models):
        raise ConsortiumError("model_id_duplicate", "two Models share an id", "give each Model its own id")
    for m in models:
        if m.model.startswith(ALIAS_PREFIXES):
            raise ConsortiumError("model_alias", f"Model '{m.model}' is an alias, not a pinned Model",
                                  "use the exact Model ID, not one starting with '~' or 'openrouter/'")


def build(seed: int = P.DEFAULT_SEED, models: list[ModelDef] | None = None) -> Pool:
    """Generate Personas, assign Models, mark the balanced 64, and name the version."""
    models = list(DEFAULT_MODELS if models is None else models)
    check_models(models)
    people = P.generate(seed)
    per = P.REPLICATES // len(models)
    reviewers: list[Reviewer] = []
    chosen_reps: dict[str, int] = {}
    used: dict[str, int] = dict.fromkeys((*wording.AGE_BANDS, *wording.GENDERS), 0)
    for pi, profile in enumerate(P.PROFILES):
        slots = [m.id for m in models for _ in range(per)]  # each Model `per` times per profile
        rng(seed, "assignment", profile).shuffle(slots)
        # Balanced 64: one matched pair per profile; Models rotate so each gets 8 pairs.
        want = models[pi % len(models)].id
        candidates = [k for k, mid in enumerate(slots) if mid == want]
        rng(seed, "balanced", profile).shuffle(candidates)
        # Greedy: take the candidate pair whose age band, then gender, is least used so far.
        base = [people[(pi * P.REPLICATES + k) * 2] for k in candidates]
        best = min(range(len(candidates)), key=lambda j: (used[base[j].age_band], used[base[j].gender]))
        chosen_reps[profile] = candidates[best]
        used[base[best].age_band] += 1
        used[base[best].gender] += 1
        for k in range(P.REPLICATES):
            for ni in range(2):
                p = people[(pi * P.REPLICATES + k) * 2 + ni]
                reviewers.append(Reviewer(
                    id=f"r{p.index + 1:03d}", partner=f"r{p.partner_index + 1:03d}", profile=p.profile,
                    replicate=p.replicate, nars=p.nars, age_band=p.age_band, gender=p.gender,
                    cultural_region=p.cultural_region, robot_experience=p.robot_experience,
                    model_id=slots[k], card=p.card, balanced_set=(k == chosen_reps[profile])))
    pool = Pool(seed=seed, wording_version=wording.WORDING_VERSION, models=models, reviewers=reviewers)
    pool.version = version_of(pool)
    return pool


def version_of(pool: Pool) -> str:
    """First 12 hex digits of the SHA-256 of the Pool's canonical content."""
    content = {"seed": pool.seed, "wording": wording.content(),
               "models": [m.model_dump() for m in pool.models],
               "reviewers": [r.model_dump() for r in pool.reviewers]}
    return sha256(canonical(content))[:12]
