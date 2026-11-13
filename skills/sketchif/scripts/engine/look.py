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
from .rules import RULES, says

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
    "rider": {"name": "Dot", "path": "M4 12a8 8 0 1 0 16 0a8 8 0 1 0 -16 0z", "turn": False},
    "riders": [],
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
# With one of these, the look has a face of its own.
OWN = {"day", "night", "font"}
# What moves on the arrows belongs to the drawing. A look without its own takes these.
MOVES = ("rider", "riders")
CHOICES, RANGES, PAPER = RULES["choices"], RULES["ranges"], RULES["paper"]
INKS = (
    *RULES["colours"],
    "tile0",
    "tile1",
    "tile2",
    *(f"{kind}{n}" for kind in ("fill", "zone") for n in range(6)),
)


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


def with_moves(look, drawing):
    """Another look of this drawing, with its running icons when it has none."""
    return {**{name: drawing.look[name] for name in MOVES if name in drawing.look}, **look}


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
    """Why people couldn't read this look, or why it isn't safe to put in a page. The page asks the
    same questions in `skin.js`."""
    if not isinstance(look, dict):
        return ["A look must be an object."]
    look = _merged(look)
    found = [
        line
        for time in ("day", "night")
        for line in _colour_problems(time, look[time], bool(look["fills"]))
    ]
    font = look["font"] if isinstance(look["font"], dict) else {"font": look["font"]}
    for name, plain in (("size", 26), ("weight", 700)):
        low, high = RULES["font"][name]
        if not _between(font.get(name, plain), low, high):
            found.append(says(f"l_{name}", a=low, b=high))
    if font.get("names", "text") not in RULES["font"]["names"]:
        found.append(says("l_names"))
    if not all(
        isinstance(v, str) and FONT.match(v)
        for k, v in font.items()
        if k not in ("weight", "size", "names")
    ):
        found.append(says("l_font"))
    if not isinstance(look["why"], str) or len(look["why"]) > 160:
        found.append(says("l_why"))
    if not _is_words(look["name"]) or not all(map(_is_words, _list(look["from"]))):
        found.append(says("l_name"))
    for name, (low, high) in RANGES.items():
        if not _between(look[name], low, high):
            found.append(says("l_range", x=name, a=low, b=high))
    for name, words in CHOICES.items():
        if look[name] not in words:
            found.append(says("l_choice", x=name, y=" or ".join(f'"{word}"' for word in words)))
    if look["shape"] != "round" and look["side"] in RULES["strips"]:
        found.append(says("l_side"))
    for name in ("groups", "fills", "zones"):
        if not all(HEX.match(str(one)) for one in _list(look[name])):
            found.append(says("l_list", x=name))
    found += [*_shape_problems(look), *font_problems(look)]
    for name, icon in look["icons"].items():
        if isinstance(icon, dict):
            found += [f'Icon "{name}" {why}' for why in _product_problems(icon)]
        else:
            found += _path_problems(f'Icon "{name}"', icon, "icon", RULES["longestIcon"])
    return found


def _colour_problems(time, colours, filled=False):
    wrong = [
        says("l_colour", t=time, x=name)
        for name, value in colours.items()
        if name not in RULES["colours"] or not HEX.match(str(value))
    ]
    if wrong:
        return wrong
    ratios = [
        (front, back, least, contrast(colours[front], colours[back]))
        for front, back, least in RULES["contrast"]
        if not (filled and back == "box")
    ]
    return [
        says("l_weak", t=time, a=front, b=back, n=f"{ratio:.1f}", m=least)
        for front, back, least, ratio in ratios
        if ratio < least
    ]


def _shape_problems(look):
    """The paper, the sign and the riders are drawn by paths, and a path can't carry code."""
    found, sign, paper = [], look["sign"], look["paper"]
    most = RULES["mostShapes"]
    if isinstance(sign, dict):
        icon = look["icons"].get(sign.get("icon"))
        if not isinstance(icon, dict) or "copy" not in icon:
            found.append('"sign" can be {"icon": "name"}, when that icon has a file.')
    elif not isinstance(sign, list) or not 0 < len(sign) <= most:
        found.append(says("l_sign", n=most))
    else:
        for one in sign:
            if not isinstance(one, list) or len(one) != 2 or one[0] not in INKS:
                found.append(says("l_sign_one", x=", ".join(INKS)))
            else:
                found += _path_problems('"sign"', one[1], "sign")
    found += _rider_problems(look)
    if paper is None:
        return found
    if not isinstance(paper, dict):
        return [*found, says("l_paper")]
    found += _path_problems('"paper"', paper.get("path"), "paper")
    for name, (low, high) in PAPER.items():
        if not _between(paper.get(name), low, high):
            found.append(says("l_paper_n", x=name, a=low, b=high))
    return found


def _rider_problems(look):
    """The running icon and the others that people can choose. One that somebody pasted on the page
    can be a closed picture in place of a path."""
    found, others = [], look["riders"]
    if not isinstance(others, list) or len(others) > RULES["mostRiders"]:
        found.append(says("l_riders", n=RULES["mostRiders"]))
        others = []
    for n, rider in enumerate((look["rider"], *others)):
        what = f'"riders" {n}' if n else '"rider"'
        if not isinstance(rider, dict) or not (
            all(isinstance(rider.get(name, False), bool) for name in ("turn", "line"))
            and all(_is_words(rider.get(name, "")) for name in ("name", "from"))
            and _is_words(rider.get("why", ""), 160)
        ):
            found.append(says("l_rider", x=what))
        elif "copy" in rider:
            found += [says("l_rider_copy", x=what)] if copy_problem(rider["copy"]) else []
        else:
            found += _path_problems(what, rider.get("path"), "rider")
    return found


def _path_problems(what, path, kind, longest=RULES["longest"]):
    """What is wrong with one path, said once: it's no path, it's too long, or it's too big."""
    grid = RULES["grids"][kind]
    if not isinstance(path, str) or not PATH.match(path.lstrip()):
        return [says("l_path", x=what)]
    if len(path) > longest:
        return [says("l_path_long", x=what, n=longest)]
    if any(abs(float(n)) > grid for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", path)):
        return [says("l_path_out", x=what, n=grid)]
    return []


def _between(value, low, high):
    return type(value) in (int, float) and low <= value <= high


def _is_words(value, most=80):
    return isinstance(value, str) and len(value) <= most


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
