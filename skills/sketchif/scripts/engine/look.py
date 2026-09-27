# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A look is small data: colours for day and night, a font, corners, lines and icons.

Nothing here knows a brand or a product. The AI makes a look for each project, and this
module only makes sure that people can read it.
"""

import math
import re

from .picture import copy_problem

PLAIN = {
    "name": "red and black",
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
    "font": "Inter, 'Helvetica Neue', Arial, sans-serif",
    "corner": 12,
    "line": 2,
    "colour": "role",
    "icons": {},
}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FONT = re.compile(r"^[\w\s,'-]+$")
ICON = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]+$")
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
    ("signal", "page", 3),
    ("signal", "box", 3),
)


def full_look(look, groups=()):
    """The project's look with the plain one behind it, and the colours that follow from it."""
    look = _merged(look)
    for time in ("day", "night"):
        look[time] = {**look[time], **_following(look[time])}
        if look["colour"] == "group":
            look[time].update(_group_colours(len(groups), time == "day"))
    return look


def _group_colours(count, day):
    """A calm colour for each group. The hues share the circle, without the red of the signal."""
    found = {}
    for n in range(count):
        hue = 70 + 250 * (n / (count - 1) if count > 1 else 0.6)
        found[f"zone{n}"] = oklch(0.93 if day else 0.25, 0.035, hue)
        found[f"tile{n}"] = oklch(0.42 if day else 0.82, 0.1, hue)
    return found


def oklch(light, chroma, hue):
    """A colour that looks as light as `light` says, whatever its hue."""
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    x = (light + 0.3963377774 * a + 0.2158037573 * b) ** 3
    y = (light - 0.1055613458 * a - 0.0638541728 * b) ** 3
    z = (light - 0.0894841775 * a - 1.291485548 * b) ** 3
    parts = (
        4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
        -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
        -0.0041960863 * x - 0.7034186147 * y + 1.707614701 * z,
    )
    screen = (12.92 * p if p <= 0.0031308 else 1.055 * p ** (1 / 2.4) - 0.055 for p in parts)
    return "#" + "".join(f"{round(255 * min(1, max(0, p))):02X}" for p in screen)


def _merged(look):
    done = {**PLAIN, **{k: v for k, v in look.items() if k in PLAIN}}
    for time in ("day", "night"):
        own = look.get(time) or {}
        done[time] = {**PLAIN[time], **own}
        ends = str(own.get("page")), str(done[time]["ink"])
        if "zone" not in own and all(map(HEX.match, ends)):
            done[time]["zone"] = mix(*ends, 0.06)
    return done


def _following(ink):
    """`pale` is for quiet words on ink, `on` for words on the signal colour, and `alarm` for a
    gap on a box."""
    return {
        "pale": mix(ink["page"], ink["ink"], 0.12),
        "on": max((ink["page"], ink["ink"]), key=lambda one: contrast(one, ink["signal"])),
        "alarm": ink["signal"] if contrast(ink["signal"], ink["box"]) >= 4.5 else ink["ink"],
    }


def mix(one, two, part):
    """A colour between two others. With `part` 0 it's the first one."""
    pairs = ((int(one[i : i + 2], 16), int(two[i : i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a + (b - a) * part):02X}" for a, b in pairs)


def look_problems(look):
    """Why people couldn't read this look, or why it isn't safe to put in a page."""
    look, found = _merged(look), []
    for time in ("day", "night"):
        colours = look[time]
        wrong = [
            f'{time} colour "{name}" must look like #1A2B3C.'
            for name, value in colours.items()
            if name not in PLAIN["day"] or not HEX.match(str(value))
        ]
        found += wrong
        if not wrong:
            for front, back, least in RULES:
                ratio = contrast(colours[front], colours[back])
                if ratio < least:
                    found.append(
                        f"{time}: {front} on {back} has contrast {ratio:.1f}. It needs {least}."
                    )
    if not FONT.match(str(look["font"])):
        found.append("The font may only hold names, commas and single quotes.")
    for name, top in (("corner", 28), ("line", 4)):
        if (
            isinstance(look[name], bool)
            or not isinstance(look[name], (int, float))
            or not 0 <= look[name] <= top
        ):
            found.append(f'"{name}" must be a number from 0 to {top}.')
    if look["colour"] not in ("role", "group"):
        found.append('"colour" is "role" or "group".')
    for name, icon in look["icons"].items():
        why = _product_problems(icon) if isinstance(icon, dict) else _icon_problems(icon)
        found += [f'Icon "{name}" {one}' for one in why]
    return found


def letters_of(name, icon):
    """The letters that stand for a product: its own ones, or the start of its name."""
    words = re.findall(r"[^\W_]+", name) or ["?"]
    short = "".join(word[0] for word in words[:3]) if len(words) > 1 else words[0][:2]
    return str(icon.get("letters") or short.capitalize())


def contrast(one, two):
    """The WCAG contrast between two colours, from 1 to 21."""
    light, dark = sorted((_brightness(one), _brightness(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def _brightness(colour):
    parts = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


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
    if not isinstance(path, str) or not ICON.match(path) or path.lstrip()[:1] not in ("M", "m"):
        return ['must be one line path on a 24 by 24 grid, like "M4 12h16".']
    if len(path) > 1200:
        return ["is too detailed. Keep it under 1200 characters."]
    if any(abs(float(n)) > 24 for n in re.findall(r"-?\d*\.?\d+", path)):
        return ["goes outside the 24 by 24 grid."]
    return []
