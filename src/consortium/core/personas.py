"""Seeded Persona generation (FR-4) and card rendering. Pure.

512 Personas = 32 Big Five profiles x 16 people. Every Persona is a separate
person with its own age, gender, region and experience; within a profile half
are at ease with robots (NARS low) and half uneasy (NARS high).
"""

from __future__ import annotations

from itertools import product

from pydantic import BaseModel

from consortium.core import wording as w
from consortium.core.util import rng

PER_PROFILE = 16
PROFILES = ["".join(p) for p in product("HL", repeat=5)]  # O, C, E, A, N
NARS = ("low", "high")
POOL_SIZE = len(PROFILES) * PER_PROFILE  # 512
DEFAULT_SEED = 1


class Persona(BaseModel):
    index: int  # 0..511
    profile: str  # e.g. "HLHLL" for O, C, E, A, N
    replicate: int  # 1..16 within the profile
    nars: str  # "low" | "high"
    age_band: str
    gender: str
    cultural_region: str
    robot_experience: str
    card: str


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
    """The 512 Personas, byte-identical for the same seed. Every Persona is a separate person.

    Balance: per profile, the 16 Personas are 8 at ease and 8 uneasy with robots, take each
    region twice, each age band four times and each gender eight times, each drawn in its own
    random order; robot experience is balanced over the pool.
    """
    exp = [w.EXPERIENCE[i % 3] for i in range(POOL_SIZE)]
    rng(seed, "personas", "experience").shuffle(exp)
    out: list[Persona] = []
    for pi, profile in enumerate(PROFILES):
        r = rng(seed, "personas", profile)
        nars = list(NARS) * (PER_PROFILE // 2)
        regions = list(w.REGIONS) * (PER_PROFILE // len(w.REGIONS))
        ages = list(w.AGE_BANDS) * (PER_PROFILE // len(w.AGE_BANDS))
        genders = list(w.GENDERS) * (PER_PROFILE // len(w.GENDERS))
        r.shuffle(nars), r.shuffle(regions), r.shuffle(ages), r.shuffle(genders)
        for k in range(PER_PROFILE):
            i = pi * PER_PROFILE + k
            out.append(Persona(
                index=i, profile=profile, replicate=k + 1, nars=nars[k], age_band=ages[k], gender=genders[k],
                cultural_region=regions[k], robot_experience=exp[i],
                card=render_card(profile, nars[k], ages[k], genders[k], regions[k], exp[i])))
    return out
