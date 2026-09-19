# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A look is small data: colours for day and night, a font, corners, lines and icons.

Nothing here knows a brand or a product. The AI makes a look for each project, and this
module only makes sure that people can read it.
"""

import re

PLAIN = {
    "name": "paper",
    "day": {
        "page": "#FBF8F1",
        "box": "#FFFFFF",
        "ink": "#17140F",
        "quiet": "#645D52",
        "line": "#4A443B",
        "rim": "#A39A8A",
        "signal": "#C8281C",
    },
    "night": {
        "page": "#15130F",
        "box": "#211E19",
        "ink": "#F4EFE5",
        "quiet": "#ACA495",
        "line": "#C9C1B2",
        "rim": "#6F675A",
        "signal": "#FF6A55",
    },
    "font": "Inter, 'Helvetica Neue', Arial, sans-serif",
    "corner": 10,
    "line": 1.5,
    "icons": {},
}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FONT = re.compile(r"^[\w\s,'-]+$")
ICON = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9\s,.eE+-]+$")
RULES = (
    ("ink", "page", 4.5),
    ("ink", "box", 4.5),
    ("quiet", "page", 4.5),
    ("quiet", "box", 4.5),
    ("line", "page", 3),
    ("signal", "page", 3),
    ("signal", "box", 3),
)


def full_look(look):
    """The project's look, with the plain one behind it for everything that is missing."""
    done = {**PLAIN, **{k: v for k, v in look.items() if k in PLAIN}}
    for time in ("day", "night"):
        done[time] = {**PLAIN[time], **(look.get(time) or {})}
    return done


def look_problems(look):
    """Why people couldn't read this look, or why it isn't safe to put in a page."""
    look, found = full_look(look), []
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
    for name, path in look["icons"].items():
        found += [f'Icon "{name}" {why}' for why in _icon_problems(path)]
    return found


def contrast(one, two):
    """The WCAG contrast between two colours, from 1 to 21."""
    light, dark = sorted((_brightness(one), _brightness(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def _brightness(colour):
    parts = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def _icon_problems(path):
    if not isinstance(path, str) or not ICON.match(path) or path.lstrip()[:1] not in ("M", "m"):
        return ['must be one line path on a 24 by 24 grid, like "M4 12h16".']
    if len(path) > 1200:
        return ["is too detailed. Keep it under 1200 characters."]
    if any(abs(float(n)) > 24 for n in re.findall(r"-?\d*\.?\d+", path)):
        return ["goes outside the 24 by 24 grid."]
    return []
