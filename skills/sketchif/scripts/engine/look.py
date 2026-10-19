# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A look is small data: colours for day and night, fonts, edges, a paper, a sign and icons.

Nothing here knows a brand or a product. The AI makes a look for each project, and this
module only makes sure that people can read it. A look never moves a box.
"""

import re

from .colour import HEX, contrast, mix, oklch
from .fonts import font_problems
from .picture import copy_problem

PLAIN = {
    "name": "Red and black",
    "from": ["Bauhaus poster", "circle and square", "one red"],
    "day": {
        "page": "#F6F0E4",
        "zone": "#EAE1CF",
        "box": "#FFFFFF",
        "ink": "#141210",
        "quiet": "#5A5248",
        "line": "#3B352D",
        "rim": "#141210",
        "signal": "#D0021B",
    },
    "night": {
        "page": "#12100E",
        "zone": "#1E1B17",
        "box": "#2A2620",
        "ink": "#F6F0E4",
        "quiet": "#B8AE9D",
        "line": "#CFC6B6",
        "rim": "#6F675A",
        "signal": "#FF4B3A",
    },
    "font": {
        "title": "Futura, 'Century Gothic', 'Helvetica Neue', Arial, sans-serif",
        "text": "Inter, 'Helvetica Neue', Arial, sans-serif",
    },
    "corner": 12,
    "line": 2,
    "shape": "round",
    "edge": "line",
    "side": "solid",
    "ground": "fill",
    "run": "line",
    "number": "round",
    "bend": 10,
    "head": 1,
    "fills": [],
    "zones": [],
    "bar": "page",
    "paper": None,
    "sign": [
        ["signal", "M2 24a22 22 0 1 0 44 0a22 22 0 1 0 -44 0z"],
        ["ink", "M24 24h22v22h-22z"],
    ],
    "rider": {"path": "M4 12a8 8 0 1 0 16 0a8 8 0 1 0 -16 0z", "turn": False},
    "pace": 750,
    "colour": "role",
    "logos": "real",
    "why": "",
    "groups": [],
    "icons": {},
    "fonts": {},
}
FONT = re.compile(r"^[\w\s,'-]+$")
PATH = re.compile(r"^[Mm][MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]*$")
LETTERS = re.compile(r"^[^\W_]{1,3}$")
NEEDED = {"from": "where the file comes from", "rule": "what its owner allows"}
RULES = (
    ("ink", "page", 4.5),
    ("ink", "box", 4.5),
    ("quiet", "page", 4.5),
    ("quiet", "box", 4.5),
    ("ink", "zone", 4.5),
    ("quiet", "zone", 4.5),
    ("line", "page", 3),
)
# With one of these, the look has a face of its own.
OWN = {"day", "night", "font"}
CHOICES = {
    "colour": ("role", "group", "part"),
    "shape": ("round", "cut", "leaf", "scoop", "pill"),
    "edge": ("line", "double", "block", "none", "shadow", "corners", "hand", "offset", "under"),
    "side": ("solid", "soft", "open", "badge", "plain", "none"),
    "ground": ("fill", "line", "dash", "none"),
    "run": ("line", "rail"),
    "number": ("round", "square"),
    "logos": ("real", "none"),
    "bar": ("page", "ink"),
}
RANGES = {
    "corner": (0, 28),
    "line": (0, 4),
    "pace": (200, 1500),
    "bend": (0, 24),
    "head": (0.6, 1.2),
}
PAPER = {"size": (8, 200), "wide": (0.3, 8), "strong": (0.02, 0.2)}
INKS = (
    "ink",
    "page",
    "signal",
    "box",
    "quiet",
    "line",
    "tile0",
    "tile1",
    "tile2",
    *(f"{kind}{n}" for kind in ("fill", "zone") for n in range(6)),
)
MOST_SHAPES, LONGEST_PATH = 6, 1500


def full_look(look, groups=()):
    """The project's look with the plain one behind it, and the colours that follow from it."""
    look = _merged(look)
    count = len(groups)
    if look["colour"] == "group" and not look["groups"]:
        # The hues share the circle, without the red of the signal.
        turns = [n / (count - 1) if count > 1 else 0.6 for n in range(count)]
        look["groups"] = [oklch(0.55, 0.1, 70 + 250 * turn) for turn in turns]
    for time in ("day", "night"):
        ink = {**look[time], **_following(look[time])}
        if own := look["groups"]:
            for n in range(count):
                zone, tile = _group_colours(own[n % len(own)], ink, time == "day")
                ink |= {
                    f"zone{n}": zone,
                    f"tile{n}": tile,
                    f"soft{n}": _soft(ink, own[n % len(own)]),
                }
        for n, fill in enumerate(look["fills"]):
            word = words_on(fill, ink)
            hush = mix(word, fill, 0.2)
            ink |= {f"fill{n}": fill, f"word{n}": word}
            ink[f"hush{n}"] = hush if contrast(hush, fill) >= 4.5 else word
        for n in range(count if look["zones"] else 0):
            ink[f"zone{n}"] = look["zones"][n % len(look["zones"])]
        look[time] = ink
    return look


def words_on(ground, ink):
    """The colour of the words on a strong colour: the first one that people read with ease."""
    deep = mix(ink["page"], "#000000", 0.72)
    ways = (ink["ink"], ink["page"], deep, "#FFFFFF", "#000000")
    return next((c for c in ways if contrast(c, ground) >= 5.5), None) or max(
        ways, key=lambda c: contrast(c, ground)
    )


def look_for_page(look, groups):
    """The look as the page reads it: every field is there, and it works out the colours that
    follow by itself. The drawing keeps the icons and the fonts."""
    full = full_look(look, groups)
    for time in ("day", "night"):
        full[time] = {name: full[time][name] for name in PLAIN["day"]}
    return {name: value for name, value in full.items() if name not in ("icons", "fonts")}


def _soft(ink, own):
    """A pale side. Words can stand on it too, because a store is that colour as a whole."""
    parts = (0.24 - step / 33 for step in range(8))
    soft = (mix(ink["box"], own, max(0, part)) for part in parts)
    names = ("ink", "quiet")
    return next((c for c in soft if min(contrast(ink[n], c) for n in names) >= 4.5), ink["box"])


def _group_colours(own, ink, day):
    """A pale one for the ground of a group, and a strong one for the tiles of its parts."""
    zone = mix(ink["page"], own, 0.13 if day else 0.24)
    for step in range(1, 6):
        # A group may not make its own words weak, so the tint gives way.
        if min(contrast(ink[name], zone) for name in ("ink", "quiet")) >= 4.5:
            break
        zone = mix(zone, ink["page"], step / 5)
    end = (
        "#000000"
        if contrast(ink["page"], "#000000") > contrast(ink["page"], "#FFFFFF")
        else "#FFFFFF"
    )
    parts = (step / 20 for step in range(20))
    tiles = (mix(own, end, part) for part in parts)
    return zone, next((tile for tile in tiles if contrast(tile, ink["page"]) >= 6.4), end)


def _merged(look):
    done = {**PLAIN, **{k: v for k, v in look.items() if k in PLAIN and v is not None}}
    if OWN & set(look):
        # These colours are not from the poster of the plain look, so nobody may say so.
        done |= {"name": look.get("name") or "Own look", "from": look.get("from") or []}
    if isinstance(done["font"], str):
        done["font"] = {"title": done["font"], "text": done["font"]}
    elif isinstance(done["font"], dict):
        done["font"] = {**PLAIN["font"], **done["font"]}
    for time in ("day", "night"):
        own = look.get(time) or {}
        done[time] = {**PLAIN[time], **own}
        ends = str(own.get("page")), str(done[time]["ink"])
        if "zone" not in own and all(map(HEX.match, ends)):
            done[time]["zone"] = mix(*ends, 0.06)
    return done


def _following(ink):
    """`pale` is for quiet words on ink, `on` for words on the signal colour, `alarm` for a gap on
    a box, `soft` for the side of a box that isn't dark, and `tip` for the edge of an arrow head."""
    clear = contrast(ink["signal"], ink["page"]) >= 3
    return {
        "soft": _soft(ink, ink["line"]),
        # A bright signal gets a dark edge. So every hue is free, and people still see the run.
        "case": "" if clear else ink["ink"],
        "tip": ink["signal"] if clear else ink["ink"],
        "pale": mix(ink["page"], ink["ink"], 0.12),
        "on": max((ink["page"], ink["ink"]), key=lambda one: contrast(one, ink["signal"])),
        "alarm": ink["signal"] if contrast(ink["signal"], ink["box"]) >= 4.5 else ink["ink"],
    }


def looks_problems(drawing):
    """What is wrong in the look of a drawing, and in the other looks that people can choose."""
    # A look that waits in the page can use the icons of the drawing, as in `chosen`.
    icons = drawing.look.get("icons") or {}
    others = [
        (id_, {**look, "icons": look.get("icons") or icons}) for id_, look in drawing.looks.items()
    ]
    more = [f'Look "{id_}": {line}' for id_, look in others for line in look_problems(look)]
    return look_problems(drawing.look) + more


def look_problems(look):
    """Why people couldn't read this look, or why it isn't safe to put in a page."""
    if not isinstance(look, dict):
        return ["A look must be an object."]
    look = _merged(look)
    found = [
        line
        for time in ("day", "night")
        for line in _colour_problems(time, look[time], bool(look["fills"]))
    ]
    font = look["font"] if isinstance(look["font"], dict) else {"font": look["font"]}
    if not _between(font.get("size", 26), 20, 60):
        found.append('The "size" of the title must be a number from 20 to 60.')
    if font.get("names", "text") not in ("text", "title"):
        found.append('"names" of the font is "text" or "title".')
    if not _between(font.get("weight", 700), 300, 900):
        found.append('The "weight" of the font must be a number from 300 to 900.')
    if not all(
        isinstance(v, str) and FONT.match(v)
        for k, v in font.items()
        if k not in ("weight", "size", "names")
    ):
        found.append("The font may only hold names, commas and single quotes.")
    if not isinstance(look["why"], str) or len(look["why"]) > 160:
        found.append('"why" is one short sentence: the reason to recommend this look.')
    if not _is_words(look["name"]) or not all(map(_is_words, _list(look["from"]))):
        found.append('"name" is one short text, and "from" is a list of short texts.')
    for name, (low, high) in RANGES.items():
        if not _between(look[name], low, high):
            found.append(f'"{name}" must be a number from {low} to {high}.')
    for name, words in CHOICES.items():
        if look[name] not in words:
            said = " or ".join(f'"{word}"' for word in words)
            found.append(f'"{name}" is {said}.')
    if look["shape"] != "round" and look["side"] in ("solid", "soft", "open"):
        found.append('A "shape" needs "side": "badge", "plain" or "none".')
    for name in ("groups", "fills", "zones"):
        if not all(HEX.match(str(one)) for one in _list(look[name])):
            found.append(f'Every colour in "{name}" must look like #1A2B3C.')
    found += [*_shape_problems(look), *font_problems(look)]
    for name, icon in look["icons"].items():
        why = _product_problems(icon) if isinstance(icon, dict) else _icon_problems(icon)
        found += [f'Icon "{name}" {one}' for one in why]
    return found


def _colour_problems(time, colours, filled=False):
    wrong = [
        f'{time} colour "{name}" must look like #1A2B3C.'
        for name, value in colours.items()
        if name not in PLAIN["day"] or not HEX.match(str(value))
    ]
    if wrong:
        return wrong
    ratios = [
        (front, back, least, contrast(colours[front], colours[back]))
        for front, back, least in RULES
        if not (filled and back == "box")
    ]
    return [
        f"{time}: {front} on {back} has contrast {ratio:.1f}. It needs {least}."
        for front, back, least, ratio in ratios
        if ratio < least
    ]


def _shape_problems(look):
    """The paper, the sign and the rider are drawn by paths, and a path can't carry code."""
    found, sign, rider, paper = [], look["sign"], look["rider"], look["paper"]
    if isinstance(sign, dict):
        icon = look["icons"].get(sign.get("icon"))
        if not isinstance(icon, dict) or "copy" not in icon:
            found.append('"sign" can be {"icon": "name"}, when that icon has a file.')
    elif not isinstance(sign, list) or not 0 < len(sign) <= MOST_SHAPES:
        found.append(f'"sign" needs one to {MOST_SHAPES} shapes, like [["ink", "M4 4h40v40H4z"]].')
    else:
        for one in sign:
            if not isinstance(one, list) or len(one) != 2 or one[0] not in INKS:
                found.append(
                    f'Every shape of "sign" is [colour, path]. Colours: {", ".join(INKS)}.'
                )
            elif why := _path_problem(one[1], 48):
                found.append(f'"sign" {why}')
    if not isinstance(rider, dict) or not isinstance(rider.get("turn", False), bool):
        found.append('"rider" is {"path": "M...", "turn": true or false}.')
    elif why := _path_problem(rider.get("path"), 24):
        found.append(f'"rider" {why}')
    if paper is None:
        return found
    if not isinstance(paper, dict):
        return [*found, '"paper" is {"size": 48, "path": "M...", "wide": 1, "strong": 0.08}.']
    if why := _path_problem(paper.get("path"), 400):
        found.append(f'"paper" {why}')
    for name, (low, high) in PAPER.items():
        if not _between(paper.get(name), low, high):
            found.append(f'"{name}" of the paper must be a number from {low} to {high}.')
    return found


def _path_problem(path, grid):
    if not isinstance(path, str) or not PATH.match(path):
        return "must be one plain SVG path that begins with M."
    if len(path) > LONGEST_PATH:
        return f"is too detailed. Keep it under {LONGEST_PATH} characters."
    if any(abs(float(n)) > grid for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", path)):
        return f"goes outside its {grid} by {grid} grid."
    return ""


def _between(value, low, high):
    return type(value) in (int, float) and low <= value <= high


def _is_words(value):
    return isinstance(value, str) and len(value) <= 80


def _list(value):
    return value if isinstance(value, list) else [None]


def letters_of(name, icon):
    """The letters that stand for a product: its own ones, or the start of its name."""
    words = re.findall(r"[^\W_]+", name) or ["?"]
    short = "".join(word[0] for word in words[:3]) if len(words) > 1 else words[0][:2]
    return str(icon.get("letters") or short.capitalize())


def _product_problems(icon):
    found = []
    if "file" in icon:
        found += [f'needs "{name}": {why}.' for name, why in NEEDED.items() if not icon.get(name)]
    if "copy" in icon and (why := copy_problem(icon["copy"])):
        found.append(why)
    if not LETTERS.match(letters_of("ok", icon)):
        found.append("may have one to three letters or numbers.")
    return found


def _icon_problems(path):
    if not isinstance(path, str) or not PATH.match(path.lstrip()):
        return ['must be one line path on a 24 by 24 grid, like "M4 12h16".']
    if len(path) > 1200:
        return ["is too detailed. Keep it under 1200 characters."]
    if any(abs(float(n)) > 24 for n in re.findall(r"-?\d*\.?\d+", path)):
        return ["goes outside the 24 by 24 grid."]
    return []
