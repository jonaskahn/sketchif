# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What the script says about a look that is allowed. It warns, and it never stops anybody."""

from colorsys import rgb_to_hsv

from .colour import CLEAR, apart, brightness, strength
from .rider import uneven
from .rules import RULES, says

GOOD = 19.5  # a little less than CLEAR, because the colours are rounded
# How strong a colour may be before it calls for attention. A page is big, so it calls earlier.
PAGE, POSTER, BOX, GREY = (RULES["strong"][name] for name in ("page", "poster", "box", "grey"))


def look_notes(look, grey=False):
    """One line for each thing that is worth another look. `look` is a full one, and `grey` asks
    about a printer without colours."""
    seen = [line for time in ("day", "night") for line in _eyes(time, look[time])]
    if grey and apart(look["day"]["signal"], look["day"]["line"], "grey") < GOOD:
        seen.append("on a grey printer, only the thicker line shows the main run.")
    return [f"{look['name']}: {line}" for line in (*seen, *loud(look), *habits(look))]


def loud(look):
    """What makes a drawing noisy. One strong colour shows the way, and four of them hide it."""
    boxes, groups = (
        {one for one in look[name] if strength(one) > BOX} for name in ("fills", "zones")
    )
    said = {}
    for time in ("day", "night"):
        page, run = (strength(look[time][name]) for name in ("page", "signal"))
        if page > POSTER:
            said.setdefault("a_page", time)
        elif page > PAGE and boxes and run > BOX:
            said.setdefault("a_all", time)
    yield from (says(key, t=time) for key, time in said.items())
    if len(boxes) > 2:
        yield says("a_boxes", n=len(boxes))
    if len(groups) > 1:
        yield says("a_groups", n=len(groups))


def like_another(look, others):
    """The name of another drawing with almost these colours. `others` is {name: full look}.
    The very same look is fine, because then the drawings belong together."""
    for name, other in others.items():
        if look["day"] != other["day"] and too_close(look, other):
            return name
    return None


def too_close(one, two):
    """Why people would take one full look for the other. None when they are clearly different."""
    day, other = one["day"], two["day"]
    near = {name: _near(day[name], other[name]) for name in ("page", "signal")}
    if near["page"] < 9 and near["signal"] < 18:
        return "they have almost the same page colour and main colour"
    faces = [look["font"]["title"].split(",")[0].strip("' ").lower() for look in (one, two)]
    boxes = [(look["shape"], look["edge"], look["side"]) for look in (one, two)]
    if faces[0] == faces[1] and boxes[0] == boxes[1]:
        return "they have the same title font and the same boxes"
    return None


def _near(one, two):
    return apart(one, two, "every")


def habits(look):
    """What looks as if nobody chose it. An AI does these things when it has no idea."""
    page, signal = _tone(look["day"]["page"]), _tone(look["day"]["signal"])
    title = look["font"]["title"]
    first = title.split(",")[0].strip("' ")
    if len([one for one in look["from"] if len(one.strip()) > 2]) < 2:
        yield says("a_from")
    if bare := _bare(look):
        yield says("a_bare", x=" and no ".join(bare))
    if 240 < signal["hue"] < 292 and signal["full"] > 0.35:
        yield says("a_violet")
    clay = 8 < signal["hue"] < 30
    cream = page["bright"] > 0.75 and 25 < page["hue"] < 65 and page["full"] > 0.03
    if cream and clay:
        yield says("a_cream")
    if (
        len(look["fills"]) + len(look["zones"]) < 3
        and page["bright"] < 0.03
        and signal["full"] > 0.75
        and signal["bright"] > 0.3
    ):
        yield says("a_neon")
    if first.lower() in RULES["everywhere"]:
        yield says("a_font", x=first)
    # A model that may not use one habit takes the next one. These are the next ones.
    if 150 < signal["hue"] < 196 and signal["full"] > 0.35 and strength(look["day"]["page"]) < PAGE:
        yield says("a_teal")
    if look["line"] >= 2 and look["edge"] in ("block", "offset"):
        yield says("a_poster")
    if len(seen := _bauhaus(look, signal)) > 1:
        yield says("a_bauhaus", x=", ".join(seen))
    if look["edge"] == "under":
        yield says("a_under")
    logos = look["logos"] != "none" and any(isinstance(one, dict) for one in look["icons"].values())
    if look["side"] == "badge" and not logos:
        yield says("a_badge")
    calm = [look["day"][name] for name in ("page", "zone", "box")]
    if all(strength(one) < GREY for one in (*calm, *look["fills"], *look["zones"])):
        yield says("a_grey")
    for n, rider in enumerate((look["rider"], *look["riders"])):
        if wrong := uneven(rider):
            yield says(wrong[0], n=wrong[1], x=f'"{rider.get("name") or n + 1}"')


def _bare(look):
    """What the look didn't take from its things. Then the drawing has a quiet stand-in there."""
    own = {
        "title font": look["font"]["title"] != RULES["noFont"],
        "sign": look["sign"],
        "running icon": look["rider"].get("path") != RULES["dot"],
    }
    return [name for name, there in own.items() if not there]


def _bauhaus(look, signal):
    """Red, black and Futura: a model takes them for "good design", and then every business gets the
    same poster. One of the three alone is fine."""
    fonts, words = RULES["bauhaus"]["fonts"], RULES["bauhaus"]["words"]
    title, ink = look["font"]["title"].lower(), _tone(look["day"]["ink"])
    red = (signal["hue"] < 14 or signal["hue"] > 345) and signal["full"] > 0.7
    thick = ink["bright"] < 0.02 and (look["line"] >= 2 or look["side"] == "solid")
    there = (any(name in title for name in fonts), red, thick)
    return [word for word, one in zip(words, there, strict=True) if one]


def _tone(colour):
    hue, full, _ = rgb_to_hsv(*(int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)))
    return {"hue": hue * 360, "full": full, "bright": brightness(colour)}


def _eyes(time, ink):
    """The main run has to differ from the other arrows, also without red and green."""
    far = min(apart(ink["signal"], ink["line"], eye) for eye in ("protan", "deutan"))
    if far < GOOD:
        yield (
            f"by {time}, colour-blind people can take the main run for another arrow "
            f"({far:.0f}, and {CLEAR} is clear). Make signal and line differ in how light they are."
        )
