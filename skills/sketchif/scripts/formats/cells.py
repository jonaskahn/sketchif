# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A finished map as shapes, words, pictures and arrows in the look of the drawing, for the tools
where people can go on with it.

`drawio.py` and `excalidraw.py` write them down. What such a tool can't draw itself (the sign of a
box, the edges of a look) is a small picture. A style has the names of draw.io, because that tool
knows the most: https://www.drawio.com/docs/reference/file-format/. `others.js` makes the same cells
on the page.
"""

import math
from dataclasses import dataclass, field, replace

from engine.change import piece
from engine.colour import mix
from engine.counts import BETWEEN, REASON_LINE, REASON_SIZE
from engine.dress import SIDE, sign
from engine.found import fact_names, line, said, words_of_facts
from engine.look import letters_of
from engine.model import flat
from engine.pack import notes
from engine.place import (
    FACT_SIZE,
    KIND_SIZE,
    LABEL_SIZE,
    NAME_SIZE,
    SCREEN_BAR,
    TITLE_SIZE,
    Box,
)
from engine.rules import RULES
from engine.shapes import chosen, gate, inside_mark
from engine.words import say

from .doors import holders
from .scene import scenes
from .worn import Dress, Worn, picture

ICON, LEFT, BARE, RIGHT = 28, 60, 20, 14  # an icon, where words begin in a box, the room after them
BIG, NORMAL, SMALL = 15, 13, 0.6  # how long the heads of arrows are: main run, others, answers
SHAPES = {"cut": "mxgraph.basic.octagon2", "scoop": "mxgraph.basic.plaque"}
SHAPES["leaf"] = "mxgraph.basic.diag_round_rect"
# How people reach another tag: the same three signs as on the page.
TAGS = {
    "in": "M7 11h10M13 7l4 4-4 4",
    "out": "M7 11h10M13 7l4 4-4 4",
    "both": "M7 11h10M10 7.5L6.500 11l3.500 3.500M14 7.5l3.500 3.500-3.500 3.500",
}


@dataclass(frozen=True)
class Line:
    """A line below the first words of a shape, in letters of its own. `what` says what it is, and
    `rows` is how the page cuts it."""

    what: str
    text: str
    rows: list
    colour: str
    size: float
    weight: int
    font: str


@dataclass
class Cell:
    """A shape, some words or a picture. `at` is (x, y, wide, high) from the corner of its `parent`.
    `rows` is how the page cuts the first words, and `more` are the lines below them. A `column` has
    a row for each of its lines and no other words. `opens` is the page behind it. A box has its
    `dress` too, for a tool that needs more of a look than the style says."""

    id: str
    text: str
    style: dict
    at: tuple
    parent: str = "1"
    fields: dict = field(default_factory=dict)
    rows: list | None = None
    more: list = field(default_factory=list)
    column: list | None = None
    opens: str | None = None
    dress: Dress | None = None


@dataclass
class Arrow:
    """An arrow between two shapes. `way` has its points from the corner of its `parent`. `spot`
    says where its words are, from -1 at its start to 1 at its end, and how far beside it."""

    id: str
    text: str
    style: dict
    start: str
    end: str
    way: list
    spot: tuple
    parent: str = "1"
    fields: dict = field(default_factory=dict)


@dataclass
class Level:
    """One drawing with everything that stands in it, the lowest first."""

    id: str
    own: str
    title: str
    background: str
    cells: list


def levels_of(drawing, sheet, look, inside=None, bare=False):
    """The levels of a file, and the copy of the data for an import. A `bare` file has no copy, no
    facts and no sources. `inside` has the smaller drawings: {id: (drawing, sheet)}."""
    all_ = scenes(drawing, sheet, [its for _, its in (inside or {}).values()])
    levels = []
    for id_, (one, its) in all_.items():
        cells = _Cells(one, its, look, drawing.inner, bare).all(_ways_up(drawing, id_))
        title = line(one.title)
        levels.append(Level(page_id(id_), id_ or "", title, look["day"]["page"], cells))
    return levels, None if bare else _copy_of(drawing.source, all_, look, look["day"])


def thanks(drawing, look):
    """Whose line icons are in the file: the whole notice of their packs."""
    icons = [part.icon for one in (drawing, *drawing.inner.values()) for part in one.parts.values()]
    return notes(look.get("packs"), icons)


def _copy_of(source, all_, look, ink):
    """What an import has to know: the data without its look, and where each box stood in the file
    and in which colours."""
    levels = {}
    for id_, (one, its) in all_.items():
        worn = Worn(one, look, ink)
        x, y, *_ = its["frame"]
        parts = its["parts"].items()
        levels[id_ or ""] = {
            "from": [x, y],
            "places": {part: about["at"][:2] for part, about in parts},
            "fills": {part: worn.part(part).fill for part, _ in parts},
            "facts": {part: " ".join(about["fact"]) for part, about in parts if "fact" in about},
        }
    return {"sketchif": 1, "data": piece(source), "levels": levels, "says": words_of_facts()}


def _ways_up(drawing, id_):
    """The drawings around this one: [(page, title)]."""
    around = {up: one.title for up, one, _ in holders(drawing, id_)} if id_ else {}
    return [(page_id(up), title) for up, title in around.items()]


def page_id(id_):
    """The name of a level in a file."""
    return f"in-{id_}" if id_ else "drawing"


class _Cells:
    """The cells of one drawing. Every method gives some of them, the lowest first."""

    def __init__(self, drawing, scene, look, inner, bare):
        self.drawing, self.scene, self.inner = drawing, scene, inner
        self.look, self.ink, self.bare = look, look["day"], bare
        self.worn, self.move = Worn(drawing, look, self.ink), [-n for n in scene["frame"][:2]]
        self.title_font, self.text_font = (family(look["font"][name]) for name in ("title", "text"))
        self.start = BARE if look["side"] == "none" else LEFT

    def all(self, up):
        return [
            *self.head(up),
            *self.groups(),
            *self.links(),  # before the boxes, so that no arrow hides the sign under a box
            *self.parts(),
            *self.doors(),
            *self.foot(),
        ]

    def at(self, x, y, group=None):
        """A point of the drawing, as the file needs it: from the corner of its container."""
        if group is None:
            return x + self.move[0], y + self.move[1]
        left, top = self.scene["groups"][group][:2]
        return x - left, y - top

    def head(self, up):
        """The sign of the look, the title with the question, and the way back up."""
        look, ink = self.look, self.ink
        size = look["font"].get("size", 26)
        ask, high = line(self.drawing.question), whole(size * 1.2) + 26
        sign = _sign(look, ink)
        left = 36 + (high + 4 if sign else 0)
        if sign:
            yield Cell("sign", "", _image(sign), (36, -high, high - 6, high - 6))
        style = _words(self.title_font, size, ink["ink"], look["font"].get("weight", 700))
        style |= {"align": "left", "verticalAlign": "top", "html": 1}
        at = (left, -high, max(600, self.scene["frame"][2] - left), high)
        more = [Line("question", ask, [ask], ink["quiet"], 15, 400, self.text_font)] if ask else []
        yield Cell("title", line(self.drawing.title), style, at, more=more)
        for n, (page, title) in enumerate(up):
            style = _words(self.text_font, 13, ink["ink"], 600) | {"align": "left", "html": 0}
            text, at = f"← {say('up_to', x=line(title))}", (36 + n * 240, -high - 36, 228, 24)
            yield Cell(f"up:{page}", text, style, at, opens=page)

    def groups(self):
        look, ink = self.look, self.ink
        lined = look["ground"] in ("line", "dash")
        for id_, (x, y, w, h) in self.scene["groups"].items():
            up, colour = self.drawing.groups[id_].group, self.worn.title(id_)
            style = {
                "rounded": 1,
                "absoluteArcSize": 1,
                "arcSize": 2 * whole(look["corner"] * 1.4),
                "container": 1,
                "collapsible": 0,
                "recursiveResize": 0,
                "fillColor": self.worn.ground(id_) if look["ground"] == "fill" else "none",
                "strokeColor": ink["rim"] if lined else "none",
                "strokeWidth": 1.25,
                **({"dashed": 1, "dashPattern": "3 5"} if look["ground"] == "dash" else {}),
                "whiteSpace": "wrap",
                **_words(self.title_font, TITLE_SIZE, colour, 700),
                **{"align": "left", "verticalAlign": "top", "html": 0},
                **{"spacing": 0, "spacingLeft": 43, "spacingRight": 5, "spacingTop": 7},
            }
            name = line(self.drawing.groups[id_].name)
            yield Cell(f"group:{id_}", name, style, (*self.at(x, y, up), w, h), _in(up))
            dot = {"rounded": 1, "absoluteArcSize": 1, "arcSize": 2 * min(5.5, look["corner"] / 4)}
            dot |= {"fillColor": colour, "strokeColor": "none", "part": 1}
            yield Cell(f"dot:{id_}", "", dot, (24, 9, 11, 11), f"group:{id_}")

    def parts(self):
        for id_, about in self.scene["parts"].items():
            part, box = self.drawing.parts[id_], Box(*about["at"])
            dress, up = self.worn.part(id_, box), part.group
            if low := about.get("room", (0, 0))[1]:  # a thin line above the reasons
                way = f"M{box.x + self.start:g} {box.bottom - low - 1:g}H{box.right - RIGHT:g}"
                rule = f'<path d="{way}" stroke="{self.ink["rim"]}" stroke-width="1"/>'
                dress = replace(dress, over=dress.over + rule)
            facts = {} if self.bare else fact_names(part.facts)
            yield Cell(
                f"part:{id_}",
                line(part.name),
                self.box(part, about, box, dress),
                (*self.at(box.x, box.y, up), box.w, box.h),
                _in(up),
                {name: said(fact) for name, fact in facts.items()},
                about["name"],
                list(self.lines(part, about, dress)),
                opens=page_id(part.inside) if part.inside else None,
                dress=dress,
            )
            yield from self.on_box(part, about, box, dress)

    def lines(self, part, about, dress):
        """What stands below the name of a box."""
        if part.kind:
            kind, rows = line(part.kind), about["kind"]
            yield Line("kind", kind, rows, dress.quiet, KIND_SIZE, 400, self.text_font)
        if fact := about.get("fact"):
            colour = dress.alarm if about.get("gap") else dress.ink
            yield Line("fact", " ".join(fact), fact, colour, FACT_SIZE, 600, self.text_font)

    def box(self, part, about, box, dress):
        look, (right, low) = self.look, about.get("room", (0, 0))
        named = self.title_font if look["font"].get("names") == "title" else self.text_font
        middle = look["side"] == "none" and not right
        return {
            **_form(look, dress, box.h),
            "fillColor": dress.fill,
            "strokeColor": dress.edge,
            "strokeWidth": dress.line,
            **({"dashed": 1, "dashPattern": RULES["dash"]["outside"]} if dress.dash else {}),
            **_shadow(look, dress),
            "whiteSpace": "wrap",
            "html": 1,
            **_words(named, NAME_SIZE, dress.ink, 700),
            "align": "center" if middle else "left",
            "verticalAlign": "middle",
            "spacing": 0,
            "spacingLeft": RIGHT if middle else self.start,
            "spacingRight": right + RIGHT + self.tail(part),
            "spacingTop": self.bar(part),
            "spacingBottom": low,
        }

    def bar(self, part):
        """How high the bar of a screen is."""
        striped = part.mark == "screen" and not part.outside
        return SCREEN_BAR if striped and self.look["side"] in RULES["strips"] else 0

    def tail(self, part):
        """How wide the lines at the end of a queue are."""
        striped = part.mark == "queue" and not part.outside
        return 22 if striped and self.look["side"] in RULES["strips"] else 0

    def on_box(self, part, about, box, dress):
        """What stands on a box and moves with it. draw.io selects the box and not these."""
        look, ink, home = self.look, self.ink, f"part:{part.id}"
        right, low = about.get("room", (0, 0))
        if dress.over:
            style, at = _image(picture(dress.over, box)), (-8, -8, box.w + 16, box.h + 16)
            yield Cell(f"mark:{part.id}", "", {**style, "part": 1}, at, home)
        if dress.logo:
            at = (dress.logo[0] - box.x, dress.logo[1] - box.y, ICON, ICON)
            style = {**_image(chosen(part, look)["copy"]), "part": 1}
            yield Cell(f"icon:{part.id}", "", style, at, home)
        if dress.letters:
            x, y, size, colour = dress.letters
            style = {**_words(self.text_font, size, colour, 800), "html": 0, "part": 1}
            at = (x - box.x - 24, y - box.y - 18, 48, 24)
            letters = letters_of(part.icon, chosen(part, look))
            yield Cell(f"icon:{part.id}", letters, style, at, home)
        if tally := about.get("tally"):
            text, size, open_ = tally
            colour = dress.alarm if open_ else dress.ink
            style = _words(self.text_font, size, colour, 600 if open_ else 700)
            style |= {"align": "right", "html": 0, "part": 1}
            end = box.w - 16 - self.tail(part)
            at = (end - right, (box.h - low + self.bar(part)) / 2 - 12, right, 24)
            yield Cell(f"count:{part.id}", text, style, at, home)
        if low:
            yield from self.reasons(part, about, box, dress, low)
        if sign := about.get("sign"):
            shape = f'<g font-family="Arial, sans-serif">{gate(*sign, 17, 0, look, ink)}</g>'
            style = {**_image(picture(shape, Box(0, 0, 34, 28), 2)), "part": 1}
            yield Cell(f"gate:{part.id}", "", style, (box.w / 2 - 19, box.h - 2, 38, 32), home)
        if part.inside:
            shape = picture(inside_mark(11, 11, ink), Box(0, 0, 22, 22), 2)
            style = {**_image(shape), "part": 1}
            yield Cell(f"holds:{part.id}", "", style, (box.w - 18, box.h - 17, 26, 26), home)

    def reasons(self, part, about, box, dress, low):
        """Why people left here: the numbers, and the words beside them."""
        first, rows, top = about.get("first", 0), about["why"], box.h - low + 3
        x, high = self.start + first + (BETWEEN if first else 0), len(rows) * REASON_LINE
        quiet = dress.quiet if part.reasons else dress.alarm
        style = {"verticalAlign": "top", "html": 1, "part": 1}
        if first:
            words = _words(self.text_font, REASON_SIZE, dress.ink, 700) | {"align": "right"}
            at, column = (self.start - 4, top, first + 4, high), [row[0] for row in rows]
            yield Cell(f"why:{part.id}", "", words | style, at, f"part:{part.id}", column=column)
        words = _words(self.text_font, REASON_SIZE, quiet, 400) | {"align": "left"}
        at, column = (x, top, box.w - x - 8, high), [row[1] for row in rows]
        yield Cell(f"reasons:{part.id}", "", words | style, at, f"part:{part.id}", column=column)

    def links(self):
        look, ink, says = self.look, self.ink, {} if self.bare else _spoken(self.drawing)
        for key, about in self.scene["links"].items():
            link, main = self.drawing.links[key], "steps" in about
            up = _around(self.drawing, link.start, link.end)
            way, wide = self.in_sight(link, about), max(1, look["line"]) * (1.75 if main else 0.875)
            grow = min(1.4, max(1, look["line"] / 2)) * look["head"]
            head = (BIG if main else NORMAL) * grow
            style = {
                "edgeStyle": "orthogonalEdgeStyle",
                "rounded": int(look["bend"] > 0),
                "arcSize": look["bend"] * 2,
                "orthogonalLoop": 1,
                "jettySize": "auto",
                "html": 0,
                "endArrow": "block",
                "endFill": 1,
                "endSize": whole(max(3, head - wide)),
                "startArrow": "block" if about.get("back") else "none",
                "startFill": 1,
                "startSize": whole(max(2, head * SMALL - wide)),
                "dashed": int(not link.waits),
                "dashPattern": RULES["dash"]["wait"],
                "strokeColor": ink["tip"] if main else ink["line"],
                "strokeWidth": wide,
                **_words(self.text_font, LABEL_SIZE, ink["ink"], 600 if main else 400),
                "labelBackgroundColor": self.worn.ground(about.get("on")),
                **_touch("exit", self.scene["parts"][link.start]["at"], way[0]),
                **_touch("entry", self.scene["parts"][link.end]["at"], way[-1]),
            }
            yield Arrow(
                f"link:{key}",
                ": ".join(filter(None, (", ".join(about.get("steps", ())), about.get("words")))),
                style,
                f"part:{link.start}",
                f"part:{link.end}",
                [self.at(*point, up) for point in way],
                _spot(way, about.get("label")),
                _in(up),
                self.fields(link, says.get(key, ())),
            )

    def in_sight(self, link, about):
        """The way of an arrow. The darker side of a box hides what comes from below, so there it
        ends under that side."""
        way = about["way"]
        if self.look["edge"] != "block":
            return way

        def end(id_, tip, before):
            x, y, w, h = self.scene["parts"][id_]["at"]
            low = tip[1] == y + h and before[1] > tip[1] and not self.drawing.parts[id_].outside
            return [tip[0], tip[1] + SIDE] if low else tip

        return [end(link.start, way[0], way[1]), *way[1:-1], end(link.end, way[-1], way[-2])]

    def fields(self, link, says):
        """What people see when they rest on an arrow: its answer, its doors, what happens on it,
        and its facts."""
        out = {}
        for name, end, door in (
            ("leaves", link.start, link.leaves),
            ("enters", link.end, link.enters),
        ):
            if door:
                small = self.inner[self.drawing.parts[end].inside]
                out[name] = line(small.parts[door].name)
        if link.answer:
            out["answer"] = link.answer
        if self.bare:
            return out
        steps = {f"step_{number}": words for number, words in says}
        return {**out, **steps, **{n: said(f) for n, f in fact_names(link.facts, steps).items()}}

    def doors(self):
        """The tags at the edge of a smaller drawing. A press goes to the drawing around it."""
        ink = self.ink
        for n, tag in enumerate(self.scene["doors"]):
            x, y, w, h = tag["at"]
            left, top = self.scene["parts"][tag["part"]]["at"][:2]
            style = {
                **{"rounded": 1, "absoluteArcSize": 1, "arcSize": 22, "fillColor": ink["page"]},
                **{"strokeColor": ink["line"], "strokeWidth": 1.25, "dashed": 1},
                "dashPattern": "4 3",
                **_words(self.text_font, 11.5, ink["ink"], 600),
                **{"align": "left", "spacing": 0, "spacingLeft": 22, "html": 0, "part": 1},
            }
            home, at = f"part:{tag['part']}", (x - left, y - top, w, h)
            yield Cell(f"door:{n}", tag["words"], style, at, home, opens=page_id(tag["up"]))
            shape = (
                f'<path d="{TAGS[tag["way"]]}" fill="none" stroke="{ink["ink"]}" '
                'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            style = {**_image(picture(shape, Box(0, 0, 22, 22), 0)), "part": 1}
            yield Cell(f"way:{n}", "", style, (x - left, y - top, 22, 22), home)

    def foot(self):
        """What the thick line with the numbers is: the name of the main run."""
        run = next(iter(self.drawing.runs.values()), None)
        if not run or not any("steps" in about for about in self.scene["links"].values()):
            return
        look, ink, high = self.look, self.ink, self.scene["frame"][3]
        shape = (
            f'<path d="M0 6H30" stroke="{ink["tip"]}" '
            f'stroke-width="{max(1, look["line"]) * 1.75:g}"/>'
        )
        yield Cell("line", "", _image(picture(shape, Box(0, 0, 30, 12), 0)), (36, high, 30, 12))
        style = _words(self.text_font, 12.5, ink["quiet"], 400) | {"align": "left", "html": 0}
        yield Cell("run", line(run.name), style, (75, high - 6, 480, 24))


def family(font):
    """The names of a font without quotes. draw.io puts them back where a name needs them."""
    return ",".join(name.strip().strip("'\"") for name in font.split(","))


def _spoken(drawing):
    """What happens on each arrow in the main run: {link key: [(number, words)]}."""
    run, out = next(iter(drawing.runs.items()), None), {}
    if not run:
        return out
    raw = flat(drawing.source["runs"][run[0]]["steps"])
    for step, (one, *_) in zip(run[1].steps, raw, strict=True):
        if step.link:
            takes = f" ({one['takes']})" if one.get("takes") else ""
            out.setdefault(step.link, []).append((step.number, f"{step.say}{takes}"))
    return out


def _form(look, dress, high):
    """The outline of a box, in the shapes that draw.io has."""
    if shape := SHAPES.get(look["shape"]):
        return {"shape": shape, "dx": look["corner"] / 2}
    if look["shape"] == "pill":
        return {"rounded": 1, "absoluteArcSize": 1, "arcSize": high if high < 90 else 72}
    return {"rounded": int(dress.round > 0), "absoluteArcSize": 1, "arcSize": 2 * dress.round}


def _shadow(look, dress):
    if not dress.behind:
        return {}
    if look["edge"] == "block":
        colour, down, blur, strong = mix(dress.strong, "#000000", 0.28), 6, 0, 100
    else:
        colour, down, blur, strong = "#000000", 4, 8, 12
    return {
        "shadow": 1,
        "shadowColor": colour,
        "shadowOffsetX": 0,
        "shadowOffsetY": down,
        "shadowBlur": blur,
        "shadowOpacity": strong,
    }


def _words(font, size, colour, weight):
    """The letters of a cell that has no colour of its own to begin with."""
    return {
        "fontFamily": font,
        "fontSize": size,
        "fontColor": colour,
        "fontStyle": int(weight >= 600),
    }


def _image(address):
    return {"shape": "image", "imageAspect": 0, "image": address}


def _sign(look, ink):
    """The sign of the look, or the logo that stands for it."""
    if isinstance(look["sign"], dict):
        return look["icons"][look["sign"]["icon"]]["copy"]
    if not look["sign"]:
        return ""
    return picture(sign(look, 0, 0, ink, 48), Box(0, 0, 48, 48), 0)


def _touch(name, box, point):
    """Where an arrow meets a box, as a part of its size. It stays there when the box moves."""
    x, y, w, h = box
    return {
        f"{name}X": round((point[0] - x) / w, 6),
        f"{name}Y": round((point[1] - y) / h, 6),
        f"{name}Dx": 0,
        f"{name}Dy": 0,
        f"{name}Perimeter": 0,
    }


def _around(drawing, one, two):
    """The smallest group around both ends of an arrow. draw.io keeps an arrow there."""
    ways = []
    for id_ in (one, two):
        way, up = [], drawing.parts[id_].group
        while up is not None:
            way.append(up)
            up = drawing.groups[up].group
        ways.append(way)
    return next((up for up in ways[0] if up in ways[1]), None)


def _spot(way, box):
    """Where the words of an arrow stand: from -1 at its start to 1 at its end, and how far beside
    it."""
    if not box:
        return 0, 0, 0
    x, y = box[0] + box[2] / 2, box[1] + box[3] / 2
    best, gone = None, 0
    for (a, b), (c, d) in zip(way, way[1:], strict=False):
        long = abs(c - a) + abs(d - b)
        near = min(max(x, min(a, c)), max(a, c)), min(max(y, min(b, d)), max(b, d))
        far = abs(near[0] - x) + abs(near[1] - y)
        if best is None or far < best[0]:
            best = far, gone + abs(near[0] - a) + abs(near[1] - b), x - near[0], y - near[1]
        gone += long
    _, at, right, down = best
    return round(2 * at / gone - 1 if gone else 0, 4), right, down


def _in(group):
    return f"group:{group}" if group is not None else "1"


def whole(number):
    """The nearest whole number, the same one as on the page."""
    return math.floor(number + 0.5)
