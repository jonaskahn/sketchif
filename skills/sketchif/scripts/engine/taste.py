# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What the script says about a look that is allowed. It warns, and it never stops anybody."""

import re
from colorsys import rgb_to_hsv

from .colour import CLEAR, apart, brightness, strength

EVERYWHERE = {
    "inter",
    "roboto",
    "poppins",
    "montserrat",
    "space grotesk",
    "outfit",
    "sora",
    "manrope",
    "dm sans",
    "plus jakarta sans",
    "geist",
    "fraunces",
    "instrument serif",
    "playfair display",
}
GOOD = 19.5  # a little less than CLEAR, because the colours are rounded
# How strong a colour may be before it calls for attention. A page is big, so it calls earlier.
PAGE, POSTER, BOX, GREY = 18, 40, 30, 2.5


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
            said.setdefault("the whole page is a strong colour. A tint of it is enough.", time)
        elif page > PAGE and boxes and run > BOX:
            said.setdefault("the page, the boxes and the main run are strong together.", time)
    yield from (f"by {time}, {line}" for line, time in said.items())
    if len(boxes) > 2:
        yield f"{len(boxes)} strong box colours. Keep one or two that mean something."
    if len(groups) > 1:
        yield f"{len(groups)} groups have a strong colour. Tints are enough to tell them apart."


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
        yield '"from" names no real things from this context. Then it could be anybody\'s.'
    if 240 < signal["hue"] < 292 and signal["full"] > 0.35:
        yield "violet is the usual pick without an idea. What is violet in this business?"
    clay = 8 < signal["hue"] < 30
    cream = page["bright"] > 0.75 and 25 < page["hue"] < 65 and page["full"] > 0.03
    if cream and clay and re.search(r"(?<!sans-)serif\s*$", title):
        yield "cream paper, a serif and a clay colour: many AI pages look like this."
    if (
        len(look["fills"]) + len(look["zones"]) < 3
        and page["bright"] < 0.03
        and signal["full"] > 0.75
        and signal["bright"] > 0.3
    ):
        yield 'nearly black with one neon colour: the usual "tech" look.'
    if first.lower() in EVERYWHERE:
        yield f"{first} is a font that is everywhere."
    # A model that may not use one habit takes the next one. These are the next ones.
    if 150 < signal["hue"] < 196 and signal["full"] > 0.35 and strength(look["day"]["page"]) < PAGE:
        yield "teal on a quiet page is the next usual pick. What is teal in this business?"
    if look["line"] >= 2 and look["edge"] in ("block", "offset"):
        yield "thick lines and a hard edge: the usual poster look. One of the two is enough."
    if look["edge"] == "under":
        yield "a line on one side only looks like a web card. Use a whole line, or none."
    calm = [look["day"][name] for name in ("page", "zone", "box")]
    if all(strength(one) < GREY for one in (*calm, *look["fills"], *look["zones"])):
        yield "everything is grey with one accent. Give the page a tint from this context."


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
