# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A draw.io file with real shapes, in the look of the drawing, that people can edit and bring back.

Each smaller drawing is a page of its own, and its box links to it. A group is a container, so its
boxes move with it. What draw.io can't draw itself (the sign of a box, the edges of a look) is a
small picture inside the box. The first page also carries a copy of the data, so that `bring.py`
can later tell what people changed.

`others.js` writes the same file on the page, letter by letter. The names and values of the styles
are the ones of https://www.drawio.com/docs/reference/file-format/ and of mxGraph.
"""

import json
import math
import re

from engine.change import piece
from engine.colour import mix
from engine.dress import sign
from engine.look import letters_of
from engine.model import flat
from engine.place import KIND_SIZE, LABEL_SIZE, NAME_SIZE, SCREEN_BAR, TITLE_SIZE, Box
from engine.rules import RULES
from engine.shapes import chosen, gate, inside_mark
from engine.words import say

from .doors import holders
from .scene import scenes
from .worn import Worn, picture

ICON, LEFT, RIGHT = 28, 60, 14  # an icon, where words begin in a box, and the room after them
BIG, NORMAL, SMALL = 15, 13, 0.6  # how long the heads of arrows are: main run, others, answers
SHAPES = {"cut": "mxgraph.basic.octagon2", "scoop": "mxgraph.basic.plaque"}
SHAPES["leaf"] = "mxgraph.basic.diag_round_rect"
# How people reach another tag: the same three signs as on the page.
TAGS = {
    "in": "M7 11h10M13 7l4 4-4 4",
    "out": "M7 11h10M13 7l4 4-4 4",
    "both": "M7 11h10M10 7.5L6.500 11l3.500 3.500M14 7.5l3.500 3.500-3.500 3.500",
}
OWN = {
    "id",
    "label",
    "placeholders",
    "placeholder",
    "tooltip",
    "link",
    "linktarget",
    "tags",
    "note",
}
OWN |= {"enters", "leaves", "answer"}
# What may stand in the name of a field in XML 1.0. Every language is fine, and a space isn't.
FIRST = (
    "A-Z_a-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u02ff\u0370-\u037d\u037f-\u1fff\u200c\u200d\u2070-\u218f"
    "\u2c00-\u2fef\u3001-\ud7ff\uf900-\ufdcf\ufdf0-\ufffd\U00010000-\U000effff"
)
NAME = f"{FIRST}0-9\u00b7\u0300-\u036f\u203f\u2040"


def to_drawio(drawing, sheet, look, inside=None, bare=False):
    """Write the drawing as an uncompressed draw.io file, by day. `inside` has the smaller ones:
    {id: (drawing, sheet)}. A `bare` file has no copy of the data, no facts and no sources."""
    all_ = scenes(drawing, sheet, [its for _, its in (inside or {}).values()])
    copy = None if bare else copy_of(drawing.source, all_, look, look["day"])
    pages = "".join(
        _Page(id_, one, its, look, drawing.inner, bare).write(_ways_up(drawing, id_), copy)
        for id_, (one, its) in all_.items()
    )
    return f'<mxfile host="sketchif">\n{pages}</mxfile>\n'


def copy_of(source, all_, look, ink):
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
    says = {"unknown": say("unknown"), "from": say("out_from", x="{x}", y="{y}")}
    return {"sketchif": 1, "data": piece(source), "levels": levels, "says": says}


def _ways_up(drawing, id_):
    """The drawings around this one: [(page, title)]."""
    around = {up: one.title for up, one, _ in holders(drawing, id_)} if id_ else {}
    return [(_page_id(up), title) for up, title in around.items()]


def _page_id(id_):
    return f"in-{id_}" if id_ else "drawing"


class _Page:
    """The cells of one page. Every method gives lines of XML."""

    def __init__(self, id_, drawing, scene, look, inner, bare):
        self.id, self.drawing, self.scene, self.inner = id_, drawing, scene, inner
        self.look, self.ink, self.bare = look, look["day"], bare
        self.worn, self.move = Worn(drawing, look, self.ink), [-n for n in scene["frame"][:2]]
        self.title_font, self.text_font = (family(look["font"][name]) for name in ("title", "text"))

    def write(self, up, copy):
        """The whole page. The copy of the data stands in the first cell of the first page."""
        own = {} if self.bare else {"sketchif_level": self.id or ""}
        if copy and not self.id:
            own["sketchif"] = json.dumps(copy, ensure_ascii=False, separators=(",", ":"))
        first = _tag("mxCell", {} if own else {"id": "0"})
        if own:
            first = _tag("UserObject", {"id": "0", "label": "", **own}, first)
        cells = [
            first + "\n",
            _tag("mxCell", {"id": "1", "parent": "0"}) + "\n",
            *self.head(up),
            *self.groups(),
            *self.links(),  # before the boxes, so that no arrow hides the sign under a box
            *self.parts(),
            *self.doors(),
            *self.foot(),
        ]
        model = {
            **{"grid": 1, "gridSize": 12, "guides": 1, "tooltips": 1, "connect": 1, "arrows": 1},
            **{"fold": 1, "page": 0, "background": self.ink["page"], "adaptiveColors": "none"},
        }
        page = {"id": _page_id(self.id), "name": _line(self.drawing.title)[:60]}
        root = f"\n<root>\n{''.join(cells)}</root>\n"
        return _tag("diagram", page, _tag("mxGraphModel", model, root)) + "\n"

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
        ask, high = _line(self.drawing.question), _whole(size * 1.2) + 26
        sign = _sign(look, ink)
        left = 36 + (high + 4 if sign else 0)
        if sign:
            yield _cell("sign", "", _image(sign), (36, -high, high - 6, high - 6))
        words = _html(self.drawing.title)
        if ask:
            words += "\n" + _div(ask, ink["quiet"], 15, self.text_font)
        style = {**_words(self.title_font, size, ink["ink"], look["font"].get("weight", 700))}
        style |= {"align": "left", "verticalAlign": "top", "html": 1}
        yield _cell(
            "title", words, style, (left, -high, max(600, self.scene["frame"][2] - left), high)
        )
        for n, (page, title) in enumerate(up):
            style = _words(self.text_font, 13, ink["ink"], 600) | {"align": "left", "html": 0}
            yield _held(
                f"up:{page}",
                f"← {say('up_to', x=_line(title))}",
                {"link": f"data:page/id,{page}"},
                style,
                (36 + n * 240, -high - 36, 228, 24),
            )

    def groups(self):
        look, ink = self.look, self.ink
        lined = look["ground"] in ("line", "dash")
        for id_, (x, y, w, h) in self.scene["groups"].items():
            up, colour = self.drawing.groups[id_].group, self.worn.title(id_)
            style = {
                "rounded": 1,
                "absoluteArcSize": 1,
                "arcSize": 2 * _whole(look["corner"] * 1.4),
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
            name = _line(self.drawing.groups[id_].name)
            yield _held(f"group:{id_}", name, {}, style, (*self.at(x, y, up), w, h), _in(up))
            dot = {"rounded": 1, "absoluteArcSize": 1, "arcSize": 2 * min(5.5, look["corner"] / 4)}
            dot |= {"fillColor": colour, "strokeColor": "none", "part": 1}
            yield _cell(f"dot:{id_}", "", dot, (24, 9, 11, 11), f"group:{id_}")

    def parts(self):
        for id_, about in self.scene["parts"].items():
            part, box = self.drawing.parts[id_], Box(*about["at"])
            dress, up = self.worn.part(id_, box), part.group
            link = {"link": f"data:page/id,{_page_id(part.inside)}"} if part.inside else {}
            facts = {} if self.bare else fact_names(part.facts)
            yield _held(
                f"part:{id_}",
                self.label(part, about, dress),
                {**link, **{name: said(fact) for name, fact in facts.items()}},
                self.box(part, about, box, dress),
                (*self.at(box.x, box.y, up), box.w, box.h),
                _in(up),
            )
            yield from self.on_box(part, about, box, dress)

    def label(self, part, about, dress):
        """The name in the letters of the box, and the other lines in their own."""
        out, font = _html(part.name), self.text_font
        if part.kind:
            out += _div(part.kind, dress.quiet, KIND_SIZE, font)
        if fact := " ".join(about.get("fact", ())):
            colour = dress.alarm if about.get("gap") else dress.ink
            out += _div(fact, colour, 12, font, 600)
        return out

    def box(self, part, about, box, dress):
        look, (right, low) = self.look, about.get("room", (0, 0))
        named = self.title_font if look["font"].get("names") == "title" else self.text_font
        middle = look["side"] == "none" and not right
        bar = SCREEN_BAR if self.barred(part) else 0
        tail = 22 if self.tailed(part) else 0
        style = {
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
            "spacingLeft": RIGHT if middle else 20 if look["side"] == "none" else LEFT,
            "spacingRight": right + RIGHT + tail,
            "spacingTop": bar,
            "spacingBottom": low,
        }
        return style

    def barred(self, part):
        return part.mark == "screen" and not part.outside and self.look["side"] in RULES["strips"]

    def tailed(self, part):
        return part.mark == "queue" and not part.outside and self.look["side"] in RULES["strips"]

    def on_box(self, part, about, box, dress):
        """What stands on a box and moves with it. draw.io selects the box and not these."""
        look, ink, home = self.look, self.ink, f"part:{part.id}"
        right, low = about.get("room", (0, 0))
        over = dress.over
        if low:
            wide = box.right - RIGHT
            left = box.x + (20 if look["side"] == "none" else LEFT)
            over += (
                f'<path d="M{left:g} {box.bottom - low - 1:g}H{wide:g}" stroke="{ink["rim"]}" '
                'stroke-width="1"/>'
            )
        if over:
            yield _cell(
                f"mark:{part.id}",
                "",
                {**_image(picture(over, box)), "part": 1},
                (-8, -8, box.w + 16, box.h + 16),
                home,
            )
        if dress.logo:
            at = (dress.logo[0] - box.x, dress.logo[1] - box.y, ICON, ICON)
            style = {**_image(chosen(part, look)["copy"]), "part": 1}
            yield _cell(f"icon:{part.id}", "", style, at, home)
        if dress.letters:
            x, y, size, colour = dress.letters
            style = {**_words(self.text_font, size, colour, 800), "html": 0, "part": 1}
            at = (x - box.x - 24, y - box.y - 18, 48, 24)
            yield _cell(
                f"icon:{part.id}", letters_of(part.icon, chosen(part, look)), style, at, home
            )
        if tally := about.get("tally"):
            text, size, open_ = tally
            colour = dress.alarm if open_ else dress.ink
            style = _words(self.text_font, size, colour, 600 if open_ else 700)
            style |= {"align": "right", "html": 0, "part": 1}
            end = box.w - 16 - (22 if self.tailed(part) else 0)
            bar = SCREEN_BAR if self.barred(part) else 0
            at = (end - right, (box.h - low + bar) / 2 - 12, right, 24)
            yield _cell(f"count:{part.id}", text, style, at, home)
        if low:
            yield from self.reasons(part, about, box, dress, low)
        if sign := about.get("sign"):
            under = Box(0, 0, 34, 28)
            shape = picture(gate(*sign, 17, 0, look, ink), under, 2)
            style = {**_image(shape), "part": 1}
            yield _cell(f"gate:{part.id}", "", style, (box.w / 2 - 19, box.h - 2, 38, 32), home)
        if part.inside:
            shape = picture(inside_mark(11, 11, ink), Box(0, 0, 22, 22), 2)
            style = {**_image(shape), "part": 1}
            at = (box.w - 18, box.h - 17, 26, 26)
            yield _cell(f"holds:{part.id}", "", style, at, home)

    def reasons(self, part, about, box, dress, low):
        """Why people left here: the numbers, and the words beside them."""
        first, left = about.get("first", 0), 20 if self.look["side"] == "none" else LEFT
        rows, top = about["why"], box.h - low + 6
        for name, n, colour, bold, side, x, wide in (
            ("why", 0, dress.ink, 700, "right", left - 4, first + 4),
            ("reasons", 1, dress.quiet if part.reasons else dress.alarm, 400, "left", None, 0),
        ):
            if not n and not first:
                continue
            x = x if x is not None else left + first + (8 if first else 0)
            wide = wide or box.w - x - 8
            words = "<br>".join(_html(row[n]) for row in rows)
            words = f'<div style="line-height:18px">{words}</div>'
            style = _words(self.text_font, 12.5, colour, bold)
            style |= {"align": side, "verticalAlign": "top", "html": 1, "part": 1}
            at = (x, top, wide, len(rows) * 18)
            yield _cell(f"{name}:{part.id}", words, style, at, f"part:{part.id}")

    def links(self):
        look, ink, says = self.look, self.ink, {} if self.bare else spoken(self.drawing)
        for key, about in self.scene["links"].items():
            link, main = self.drawing.links[key], "steps" in about
            up = _around(self.drawing, link.start, link.end)
            way, wide = about["way"], max(1, look["line"]) * (1.75 if main else 0.875)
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
                "endSize": _whole(max(3, head - wide)),
                "startArrow": "block" if about.get("back") else "none",
                "startFill": 1,
                "startSize": _whole(max(2, head * SMALL - wide)),
                "dashed": int(not link.waits),
                "dashPattern": RULES["dash"]["wait"],
                "strokeColor": ink["tip"] if main else ink["line"],
                "strokeWidth": wide,
                **_words(self.text_font, LABEL_SIZE, ink["ink"], 600 if main else 400),
                "labelBackgroundColor": self.worn.ground(about.get("on")),
                **_touch("exit", self.scene["parts"][link.start]["at"], way[0]),
                **_touch("entry", self.scene["parts"][link.end]["at"], way[-1]),
            }
            yield _arrow(
                f"link:{key}",
                ": ".join(filter(None, (", ".join(about.get("steps", ())), about.get("words")))),
                self.fields(link, says.get(key, ())),
                style,
                f"part:{link.start}",
                f"part:{link.end}",
                [self.at(*point, up) for point in way],
                _spot(way, about.get("label")),
                _in(up),
            )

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
                out[name] = _line(small.parts[door].name)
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
            home = f"part:{tag['part']}"
            link = {"link": f"data:page/id,{_page_id(tag['up'])}"}
            yield _held(f"door:{n}", tag["words"], link, style, (x - left, y - top, w, h), home)
            shape = (
                f'<path d="{TAGS[tag["way"]]}" fill="none" stroke="{ink["ink"]}" '
                'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            style = {**_image(picture(shape, Box(0, 0, 22, 22), 0)), "part": 1}
            yield _cell(f"way:{n}", "", style, (x - left, y - top, 22, 22), home)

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
        yield _cell("line", "", _image(picture(shape, Box(0, 0, 30, 12), 0)), (36, high, 30, 12))
        style = _words(self.text_font, 12.5, ink["quiet"], 400) | {"align": "left", "html": 0}
        yield _cell("run", _line(run.name), style, (75, high - 6, 480, 24))


def family(font):
    """The names of a font without quotes. draw.io puts them back where a name needs them."""
    return ",".join(name.strip().strip("'\"") for name in font.split(","))


def fact_names(facts, taken=()):
    """The name of each fact as a field in XML: {field: fact}. It stays readable in every
    language."""
    out = {}
    for fact in facts:
        name = re.sub(f"[^{NAME}]", "_", fact.name).strip("_") or "fact"
        if not re.match(f"[{FIRST}]", name) or name.lower() in OWN or name.startswith("sketchif"):
            name = f"fact_{name}"
        while name in out or name in taken:
            name += "_"
        out[name] = fact
    return out


def said(fact):
    """A fact in one line, with its source."""
    value = fact.value or say("unknown")
    return say("out_from", x=value, y=fact.source) if fact.source else value


def spoken(drawing):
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
    """In a draw.io style, ";" ends a value. So its data addresses have no ";base64"."""
    return {"shape": "image", "imageAspect": 0, "image": address.replace(";base64", "")}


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


# ---------- XML ----------


def _arrow(id_, label, fields, style, start, end, way, spot, parent):
    at, right, down = spot
    points = "".join(_tag("mxPoint", {"x": x, "y": y}) for x, y in way[1:-1])
    shape = _tag("Array", {"as": "points"}, points) if points else ""
    if right or down:
        shape += _tag("mxPoint", {"x": right, "y": down, "as": "offset"})
    place = _tag(
        "mxGeometry", {**({"x": at} if at else {}), "relative": 1, "as": "geometry"}, shape
    )
    about = {"style": _style(style), "edge": 1, "parent": parent, "source": start, "target": end}
    return (
        _tag("object", {"id": id_, "label": label, **fields}, _tag("mxCell", about, place)) + "\n"
    )


def _held(id_, label, fields, style, at, parent="1"):
    """A shape that carries fields of its own."""
    style = _bare_words(style)
    kind = "object" if id_.startswith(("part:", "group:")) else "UserObject"
    cell = _tag("mxCell", {"style": _style(style), "vertex": 1, "parent": parent}, _place(at))
    return _tag(kind, {"id": id_, "label": label, **fields}, cell) + "\n"


def _cell(id_, value, style, at, parent="1"):
    about = {
        "id": id_,
        "value": value,
        "style": _style(_bare_words(style)),
        "vertex": 1,
        "parent": parent,
    }
    return _tag("mxCell", about, _place(at)) + "\n"


def _bare_words(style):
    """Words alone. Without this, draw.io gives them a blue box."""
    if "shape" in style or "fillColor" in style:
        return style
    return {"text": None, "fillColor": "none", "strokeColor": "none", **style}


def _place(at):
    names = ("x", "y", "width", "height")
    return _tag("mxGeometry", {**dict(zip(names, at, strict=True)), "as": "geometry"})


def _style(style):
    return "".join(
        f"{name};" if value is None else f"{name}={_number(value)};"
        for name, value in style.items()
    )


def _whole(number):
    """The nearest whole number, the same one as on the page."""
    return math.floor(number + 0.5)


def _number(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def _tag(name, fields, inner=""):
    about = "".join(f' {key}="{_quoted(value)}"' for key, value in fields.items())
    return f"<{name}{about}>{inner}</{name}>" if inner else f"<{name}{about}/>"


def _quoted(value):
    """A value in XML. A sign that XML can't hold goes away."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", _number(value))
    codes = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}
    codes |= {"\n": "&#10;", "\r": "&#13;", "\t": "&#9;"}
    return re.sub(r'[&<>"\n\r\t]', lambda found: codes[found[0]], text)


def _line(text):
    return " ".join(text.split())


def _html(text):
    text = _line(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return text.replace('"', "&quot;")


def _div(text, colour, size, font, weight=400):
    """A line of a label in letters of its own."""
    names = ",".join(f"'{name}'" if re.search(r"\W", name) else name for name in font.split(","))
    names = names.replace("'sans-serif'", "sans-serif")
    style = f"font-size:{size:g}px;font-weight:{weight};font-family:{names};color:{colour}"
    return f'<div style="{style}">{_html(text)}</div>'
