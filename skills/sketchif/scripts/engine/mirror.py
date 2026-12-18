# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A drawing for people who read from right to left.

Everything is placed and drawn from left to right, as always. At the very end the finished picture
is turned about its middle, like in a mirror. Only places turn: words and icons stay as they are. So
no other file has to know about it, and `mirror.js` does the same on the page.

A line of words begins at its right end then. SVG has `direction="rtl"` for this, but many programs
that open a picture don't know it, and all of them know `text-anchor` and the invisible signs of
Unicode. So these two are used: https://www.w3.org/International/questions/qa-bidi-unicode-controls
"""

import re
from dataclasses import replace
from functools import wraps
from html import escape, unescape

from .words import FIRST, LAST, RIGHT, is_rtl, speaking, whole

PIECE = re.compile(r"""<(/?)([\w:]+)((?:\s+[\w:-]+=(?:"[^"]*"|'[^']*'))*)\s*(/?)>|([^<>]+)""")
VALUE = re.compile(r'([\w:-]+)="([^"]*)"')
STEP = re.compile(r"([A-DF-Za-df-z])([^A-DF-Za-df-z]*)")
NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?")
MOVED = re.compile(r"translate\((\S+) (\S+)\)(?: scale\((\S+)\))?")
GROWN = re.compile(r"scale\((\S+)\)")
ALONE = re.compile(f"{FIRST}[^{FIRST}{LAST}]*{LAST}")  # words that go their own way, and no others
SPOT = re.compile(r"-?[\d.]+ -?[\d.]+")
# Small pictures on a grid of their own keep their way: how wide the grid is. All others with a
# scale are drawn around their middle.
GRIDS = {"mark": 24, "does": 24, "sign": 48}
STILL = ("defs", "style", "title", "desc", "svg")


def as_read(draw):
    """For a function that takes a drawing first and gives a picture. It speaks the language of the
    drawing, and people see the picture in the direction in which they read."""

    @wraps(draw)
    def speak(drawing, *more, **named):
        with speaking(drawing.language):
            return seen(draw(drawing, *more, **named))

    return speak


def seen(svg):
    """The finished picture as people see it who read the language that is spoken now."""
    return mirrored(svg) if is_rtl() else svg


def across(sheet, middle=None):
    """The same boxes, arrows and labels in the mirror. `middle` is twice the place of the line in
    which they turn. Without it, the sheet turns about its own middle and covers the same paper."""
    if middle is None:
        middle = 2 * sheet.frame.x + sheet.frame.w

    def boxes(table):
        return {k: replace(b, x=middle - b.x - b.w) for k, b in table.items()}

    return replace(
        sheet,
        boxes=boxes(sheet.boxes),
        borders=boxes(sheet.borders),
        labels=boxes(sheet.labels),
        lines={k: [(middle - x, y) for x, y in line] for k, line in sheet.lines.items()},
        wish={k: (middle - x, y) for k, (x, y) in sheet.wish.items()},
    )


def mirrored(svg):
    """The finished picture in the mirror. It covers the same paper as before."""
    open_ = []  # for each open tag: its name, and twice the place of the line. None: it stays

    def turn(one):
        end, name, values, alone, words = one.groups()
        if words is not None:
            inside, middle = open_[-1] if open_ else ("", None)
            speaks = inside in ("text", "tspan") and middle is not None
            return escape(line(unescape(words))) if speaks else words
        if end:
            open_.pop()
            return one[0]
        if not open_:
            middle = _middle(values)
        elif (middle := open_[-1][1]) is not None:
            values, middle = _turned(name, values, middle)
        if not alone:
            open_.append((name, middle))
        return f"<{name}{values}{alone}>"

    return PIECE.sub(turn, svg)


def line(words):
    """A line of a picture, which has to say itself that it goes from right to left."""
    words = whole(words)
    return words if ALONE.fullmatch(words) else _said(words)


def _said(words):
    return words if re.fullmatch(r"\w*", words) else f"{RIGHT}{words}{LAST}"


def _middle(values):
    own = dict(VALUE.findall(values))
    x, _, wide, _ = map(float, (own.get("data-full") or own["viewBox"]).split())
    return 2 * x + wide


def _turned(name, values, middle):
    """The values of one shape in the mirror, and the line in which its inside turns."""
    own, inside = dict(VALUE.findall(values)), None if name in STILL else middle
    wide, move = own.get("width", "0"), own.get("transform", "")
    if move and not (found := MOVED.fullmatch(move)):
        grown = GROWN.fullmatch(move)
        return values, middle / float(grown[1]) if grown else None
    if move:
        x, y, size = float(found[1]), found[2], found[3]
        if size:
            grid = GRIDS.get(own.get("class"), 0) * float(size)
            move = f"translate({_g(middle - x - grid)} {y}) scale({size})"
            return _with(values, {"transform": move}), None
        own["transform"] = f"translate({_g(-x)} {y})"
    if "x" in own and NUMBER.fullmatch(wide):
        own["x"] = _g(middle - float(own["x"]) - float(wide))
    if "cx" in own:
        own["cx"] = _g(middle - float(own["cx"]))
    if "d" in own:
        own["d"] = STEP.sub(lambda one: _step(*one.groups(), middle), own["d"])
    for key, join in (("data-way", ","), ("data-tip", " "), ("data-at", " ")):
        if key == "data-way" and key in own or SPOT.fullmatch(own.get(key, "")):
            first = re.compile(rf"(-?[\d.]+)(?={join}-?[\d.]+)" if join == "," else r"^(-?[\d.]+)")
            own[key] = first.sub(lambda one: _g(middle - float(one[1])), own[key])
    values = _with(values, own)
    if name == "text":  # it begins at its other end
        side = own.pop("text-anchor", "start")
        values = values.replace(f' text-anchor="{side}"', "")
        side = {"start": "end", "end": "start"}.get(side, side)
        values += "" if side == "start" else f' text-anchor="{side}"'
    return values, inside


def _with(values, own):
    return VALUE.sub(lambda one: f'{one[1]}="{own.get(one[1], one[2])}"', values)


def _step(sign, numbers, middle):
    """One step of a path. A small letter counts from the last point, so only its way turns."""
    many, count = {"A": 7, "H": 1}.get(sign.upper(), 2), iter(range(len(numbers)))

    def turn(one):
        n, value = next(count) % many, float(one[0])
        if sign in "VvZz":
            return one[0]
        if many == 7 and n == 4:  # an arc goes around the other way
            return "0" if value else "1"
        if n != (5 if many == 7 else 0):
            return one[0]
        return _g(-value if sign.islower() else middle - value)

    return sign + NUMBER.sub(turn, numbers)


def _g(value):
    return f"{round(value, 3) + 0:.10g}"
