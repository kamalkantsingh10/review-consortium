"""Persona card wording. Part of a Pool version's content (AD-9).

ADULT wording was approved by Kamal on 2026-10-02 (archive: persona-card-wording-draft.md).
CHILD wording (ages 8 to 12) is a DRAFT written on 2026-12-05 and is NOT yet approved.
"""

from __future__ import annotations

WORDING_VERSION = "2026-12-05-child-draft"
CHILD_WORDING_APPROVED = False

DEMOGRAPHIC = "You are {gender}, {age_band}, from {cultural_region}, with {robot_experience} experience of robots."
DEMOGRAPHIC_CHILD = "You are a {gender}, {age_band}, from {cultural_region}. You have {robot_experience}."

TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")

ADULT = {
    "openness": {
        "H": "You enjoy new ideas and unfamiliar experiences, and you like to try things a different way.",
        "L": "You prefer familiar things and practical, well-tried ways of doing them.",
    },
    "conscientiousness": {
        "H": "You plan ahead, keep things organised and like to finish what you start.",
        "L": "You take things as they come and do not worry much about plans or details.",
    },
    "extraversion": {
        "H": "You are outgoing and talkative, and being around other people gives you energy.",
        "L": "You are quiet and reserved, and you prefer calm settings or small groups.",
    },
    "agreeableness": {
        "H": "You are warm and cooperative, and you usually give others the benefit of the doubt.",
        "L": "You say what you think plainly, and you trust others once they have shown they are reliable.",
    },
    "neuroticism": {
        "H": "You feel stress quickly and often worry about things going wrong.",
        "L": "You stay calm under pressure and rarely worry for long.",
    },
    "nars": {
        "low": "You feel comfortable around robots and would be at ease interacting with one.",
        "high": "You feel uneasy around robots and would rather keep some distance from them.",
    },
}

CHILD = {
    "openness": {
        "H": "You love trying new things and asking lots of questions about how things work.",
        "L": "You like the games and things you already know best.",
    },
    "conscientiousness": {
        "H": "You like to keep your things tidy and finish what you start.",
        "L": "You do things as they come and do not mind a bit of a mess.",
    },
    "extraversion": {
        "H": "You like talking and playing with lots of other children.",
        "L": "You are quiet, and you like playing alone or with one or two friends.",
    },
    "agreeableness": {
        "H": "You are kind, you share, and you believe what people tell you.",
        "L": "You say what you think, and it takes you a while to trust someone new.",
    },
    "neuroticism": {
        "H": "You get worried or upset easily when something goes wrong.",
        "L": "You stay calm and do not worry much.",
    },
    "nars": {
        "low": "You think robots are fun and you would like to play with one.",
        "high": "Robots make you a bit nervous and you would rather not get too close to one.",
    },
}

AGE_BANDS = ("8-12", "13-17", "18-35", "36-60")
GENDERS = ("female", "male")
REGIONS = (
    "western_europe", "eastern_europe", "north_america", "latin_america",
    "east_asia", "south_asia", "middle_east_north_africa", "sub_saharan_africa",
)
EXPERIENCE = ("none", "some", "regular")

PHRASES = {
    "age_band": {"8-12": "aged 8 to 12", "13-17": "aged 13 to 17", "18-35": "aged 18 to 35", "36-60": "aged 36 to 60"},
    "gender": {"female": "female", "male": "male"},
    "gender_child": {"female": "girl", "male": "boy"},
    "cultural_region": {
        "western_europe": "Western Europe", "eastern_europe": "Eastern Europe",
        "north_america": "North America", "latin_america": "Latin America",
        "east_asia": "East Asia", "south_asia": "South Asia",
        "middle_east_north_africa": "the Middle East or North Africa",
        "sub_saharan_africa": "Sub-Saharan Africa",
    },
    "robot_experience": {"none": "no", "some": "some", "regular": "regular"},
    "robot_experience_child": {
        "none": "never seen a real robot up close",
        "some": "seen or played with a robot a few times",
        "regular": "a robot at home or school that you see often",
    },
}


def content() -> dict:
    """Everything here that shapes a card, for the Pool version hash."""
    return {"version": WORDING_VERSION, "demographic": DEMOGRAPHIC, "demographic_child": DEMOGRAPHIC_CHILD,
            "adult": ADULT, "child": CHILD, "phrases": PHRASES}
