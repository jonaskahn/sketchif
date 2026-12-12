# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A look on the boxes and groups of one map, in real values, for the tools that draw them again.

A box is drawn by the same code as on the page (`shapes.py`) and then taken apart: its fill and its
edge become a shape of the other tool, and what lies over it becomes a small picture.
`others.js` does the same on the page.
"""

import re
from base64 import b64encode
from dataclasses import dataclass

from engine.look import full_look, words_on
from engine.nest import levels
from engine.paint import dressed
from engine.place import Box
from engine.shapes import body, filled

PLATE = re.compile(r'^(.*?)<(?:rect|path) ([^>]*)class="box" ([^>]*)/>(.*)$', re.S)
# A logo and letters are shapes of their own, so that people can take another one there.
LOGO = re.compile(r'<image x="([^"]*)" y="([^"]*)"[^>]*/>')
LETTERS = re.compile(
    r'<text x="([^"]*)" y="([^"]*)" font-size="([^"]*)" [^>]*fill="([^"]*)"[^>]*>[^<]*</text>'
)
ANY = Box(0, 0, 168, 72)
AIR = 8  # around a picture, for lines that leave the box a little


@dataclass(frozen=True)
class Dress:
    """One box: where it is, its fill, its line, how round it is, and the shapes behind it and over
    it. `plate` is the box alone. `logo` is where a logo stands, (x, y), and `letters` is (x, y,
    size, colour)."""

    box: Box
    fill: str
    edge: str
    line: float
    round: float
    dash: bool
    behind: str
    plate: str
    over: str
    ink: str
    quiet: str
    alarm: str
    strong: str
    logo: tuple | None = None
    letters: tuple | None = None


class Worn:
    """The colours of one map in one look. `ink` has the real values of one time of the day."""

    def __init__(self, drawing, look, ink):
        self.drawing, self.look, self.ink = drawing, look, ink
        self.numbers = {id_: n for n, id_ in enumerate(drawing.groups)}

    def ground(self, id_):
        """The colour behind what stands in a group. One inside another one is light again."""
        depth, up = 0, id_
        while up is not None:
            depth, up = depth + 1, self.drawing.groups[up].group
        if self.look["ground"] != "fill" or not depth % 2:
            return self.ink["page"]
        return self.ink.get(f"zone{self.numbers[id_]}", self.ink["zone"])

    def title(self, id_):
        """The colour of the name of a group."""
        return words_on(self.ground(id_), self.ink) if self.look["zones"] else self.ink["ink"]

    def part(self, id_, box=ANY):
        """One box, taken apart."""
        part, look = self.drawing.parts[id_], self.look
        own = dressed(self.drawing, part, look, self.ink)
        drawn = body(part, self.numbers.get(part.group), box, look, own, self.ground(part.group))
        behind, form, pen, over = PLATE.match(drawn).groups()
        said = dict(re.findall(r'([\w-]+)="([^"]*)"', f"{form}{pen}"))
        dark, logo, letters = filled(part, look), LOGO.search(over), LETTERS.search(over)
        return Dress(
            box=box,
            fill=said["fill"],
            edge=said["stroke"],
            line=float(said["stroke-width"]),
            round=float(said.get("rx", 0)),
            dash=part.outside,
            behind=behind,
            plate=drawn[len(behind) : len(drawn) - len(over)],
            over=LETTERS.sub("", LOGO.sub("", over)),
            ink=self.ink["page"] if dark else own["ink"],
            quiet=self.ink["pale"] if dark else own["quiet"],
            alarm=self.ink["page"] if dark else own["alarm"],
            strong=own.get("edge", self.ink["ink"]),
            logo=logo and tuple(map(float, logo.groups())),
            letters=letters and (*map(float, letters.groups()[:3]), letters[4]),
        )


def look_for_all(drawing):
    """The full look with a colour for every group, also when a smaller drawing has more of them."""
    first = full_look(drawing.look, drawing.groups)
    most = max((one.groups for one in levels(drawing)), key=len)
    return full_look({**drawing.look, "groups": first["groups"]}, most)


def picture(shapes, box, air=AIR):
    """Some shapes as a closed picture, with a little air around the box."""
    x, y, w, h = box.x - air, box.y - air, box.w + 2 * air, box.h + 2 * air
    text = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" '
        f'viewBox="{x:g} {y:g} {w:g} {h:g}">{shapes}</svg>'
    )
    return f"data:image/svg+xml;base64,{b64encode(text.encode()).decode()}"
