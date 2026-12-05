"""Seeded Persona generation (FR-4) and card rendering. Pure.

512 Personas = 32 Big Five profiles x 8 replicates x 2 NARS bands. The two NARS
bands of one (profile, replicate) are a matched pair: identical in every other
attribute, so a pair differs only in attitude to robots.
"""

from __future__ import annotations

from itertools import product

from pydantic import BaseModel

from consortium.core import wording as w
from consortium.core.util import rng

REPLICATES = 8
PROFILES = ["".join(p) for p in product("HL", repeat=5)]  # O, C, E, A, N
NARS = ("low", "high")
POOL_SIZE = len(PROFILES) * REPLICATES * len(NARS)  # 512
DEFAULT_SEED = 1


class Persona(BaseModel):
    index: int  # 0..511
    profile: str  # e.g. "HLHLL" for O, C, E, A, N
    replicate: int  # 1..8
    nars: str  # "low" | "high"
    age_band: str
    gender: str
    cultural_region: str
    robot_experience: str
    card: str

    @property
    def partner_index(self) -> int:
        return self.index + 1 if self.index % 2 == 0 else self.index - 1


def render_card(profile: str, nars: str, age_band: str, gender: str, region: str, experience: str) -> str:
    child = age_band == "8-12"
    words = w.CHILD if child else w.ADULT
    if child:
        first = w.DEMOGRAPHIC_CHILD.format(
            gender=w.PHRASES["gender_child"][gender], age_band=w.PHRASES["age_band"][age_band],
            cultural_region=w.PHRASES["cultural_region"][region],
            robot_experience=w.PHRASES["robot_experience_child"][experience])
    else:
        first = w.DEMOGRAPHIC.format(
            gender=w.PHRASES["gender"][gender], age_band=w.PHRASES["age_band"][age_band],
            cultural_region=w.PHRASES["cultural_region"][region],
            robot_experience=w.PHRASES["robot_experience"][experience])
    lines = [first] + [words[t][lv] for t, lv in zip(w.TRAITS, profile, strict=True)] + [words["nars"][nars]]
    return "\n".join(lines)


def generate(seed: int = DEFAULT_SEED) -> list[Persona]:
    """The 512 Personas, byte-identical for the same seed.

    Balance: per profile, the 8 replicates take each region once, each age band
    twice and each gender four times; robot experience is balanced over the pool.
    """
    bases = len(PROFILES) * REPLICATES  # 256
    exp = [w.EXPERIENCE[i % 3] for i in range(bases)]
    rng(seed, "personas", "experience").shuffle(exp)
    out: list[Persona] = []
    for pi, profile in enumerate(PROFILES):
        r = rng(seed, "personas", profile)
        regions = list(w.REGIONS)
        ages = list(w.AGE_BANDS) * 2
        genders = list(w.GENDERS) * 4
        r.shuffle(regions), r.shuffle(ages), r.shuffle(genders)
        for k in range(REPLICATES):
            for ni, nars in enumerate(NARS):
                e = exp[pi * REPLICATES + k]
                out.append(Persona(
                    index=(pi * REPLICATES + k) * 2 + ni, profile=profile, replicate=k + 1, nars=nars,
                    age_band=ages[k], gender=genders[k], cultural_region=regions[k], robot_experience=e,
                    card=render_card(profile, nars, ages[k], genders[k], regions[k], e)))
    return out
