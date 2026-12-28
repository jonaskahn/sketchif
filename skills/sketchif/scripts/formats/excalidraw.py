# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""An Excalidraw file in the look of the drawing, that people can edit and bring back.

Every drawing is a frame, one beside the other, and a box that holds one links to its frame. What
belongs together is a group there: a box with its words and signs, and all boxes of a group with it.
Arrows are bound to their boxes, and their words to them. The letters are plain, and so are the
lines, apart from a look with the edge "hand".

Every element says which one it is here. The first frame also carries a copy of the data, so that
`bring.py` can later tell what people changed. `others.js` writes the same file on the page, letter
by letter. The fields are the ones of `types.ts` and `restore.ts` in
https://github.com/excalidraw/excalidraw.
"""

import json
import math
import re

from engine.place import FACT_GAP, FACT_LINE, KIND_LINE, NAME_LINE, Box
from engine.words import in_its_words

from .cells import Arrow, levels_of, thanks, whole
from .worn import picture

PLAIN, FIXED = 2, 3  # the fonts Helvetica and Cascadia. Its own one looks like handwriting
AIR, BETWEEN = 36, 120  # inside a frame, and from one to the next
HIGH = {"name": NAME_LINE, "kind": KIND_LINE, "fact": FACT_LINE}  # a line of a box, as on the page
LINK = "https://excalidraw.com/?element="  # how a link to another element looks there
BROAD = "ABCDEFGHIJKLMNOPQRSTUVWXYZmw%@&"
HAND = re.compile(
    r'<path d="M[^"]*" fill="none" stroke="([^"]*)" stroke-width="([^"]*)" stroke-linecap="round"/>'
)
# With these edges, the sign of a box is all that a look adds to it.
NATIVE = ("line", "none", "shadow", "block", "hand")


@in_its_words
def to_excalidraw(drawing, sheet, look, inside=None, bare=False):
    """Write the drawing by day. `inside` has the smaller ones: {id: (drawing, sheet)}. A `bare`
    file has no copy of the data and no fields of ours."""
    levels, copy = levels_of(drawing, sheet, look, inside, bare)
    elements, files, x = [], {}, 0
    for level in levels:
        frame = _Frame(level, look, files, bare)
        elements += frame.write(x, None if level.own else copy)
        x += frame.wide + BETWEEN
    for n, one in enumerate(elements, 1):
        one["seed"] = n
    state = {"gridSize": 12, "gridStep": 5, "gridModeEnabled": False}
    state["viewBackgroundColor"] = levels[0].background
    file = {"type": "excalidraw", "version": 2, "source": "sketchif"}
    file |= {"credits": said} if (said := thanks(drawing, look)) else {}
    file |= {"elements": elements, "appState": state, "files": files}
    return json.dumps(_numbers(file), ensure_ascii=False, separators=(",", ":")) + "\n"


class _Frame:
    """One drawing in its frame."""

    def __init__(self, level, look, files, bare):
        self.level, self.look, self.files, self.bare = level, look, files, bare
        self.rough = int(look["edge"] == "hand")
        self.cells = {one.id: one for one in level.cells}
        self.out, self.bound = [], {}

    def write(self, x, copy):
        """The elements, from the lowest to the frame, with their places in the whole file."""
        for one in self.level.cells:
            if isinstance(one, Arrow):
                self.arrow(one)
            elif "image" in one.style:
                if not one.id.startswith("mark:"):  # `box` draws these in its own way
                    self.image(one.id, one.style["image"], self.corner(one.id), one.at[2:])
            else:
                self.shape(one)
        for one in self.out:
            one["boundElements"] = self.bound.get(one["id"], [])
        spots = [
            (one["x"] + a, one["y"] + b)
            for one in self.out
            for a, b in one.get("points") or ((0, 0), (one["width"], one["height"]))
        ]
        left, top = (whole(min(spot[n] for spot in spots)) - AIR for n in (0, 1))
        right, low = (whole(max(spot[n] for spot in spots)) + AIR for n in (0, 1))
        self.wide = right - left
        for one in self.out:
            one["x"], one["y"] = one["x"] - left + x, one["y"] - top
        frame = self.element("", "frame", (x, 0), (self.wide, low - top), name=self.level.title)
        frame["id"], frame["frameId"], frame["boundElements"] = self.level.id, None, []
        if not self.bare:
            # Where the frame was, and where the drawing begins in it.
            frame["customData"] = {
                "sketchif": self.level.id,
                "sketchif_at": [x, 0, self.wide, low - top, -left, -top],
                **({"sketchif_copy": _json(copy)} if copy else {}),
            }
        return [*self.out, frame]

    # ---------- where things are ----------

    def corner(self, id_):
        """The left top corner of a cell in the whole drawing."""
        x = y = 0
        while id_ in self.cells:
            one = self.cells[id_]
            x, y, id_ = x + one.at[0], y + one.at[1], one.parent
        return x, y

    def groups(self, id_):
        """The groups around a cell, the smallest one first: its box, and the groups of the box."""
        out = []
        while id_ in self.cells:
            if id_.startswith(("part:", "group:")):
                out.append(self.name(id_))
            id_ = self.cells[id_].parent
        return out

    def name(self, id_):
        return f"{self.level.id}/{id_}"

    # ---------- elements ----------

    def element(self, id_, kind, at, size, **more):
        """One element with every field that Excalidraw gives to each of them."""
        name, cell = self.name(id_), id_.split("/")[0]
        one = {
            **{"id": name, "type": kind, "x": at[0], "y": at[1]},
            **{"width": size[0], "height": size[1], "angle": 0},
            **{"strokeColor": "transparent", "backgroundColor": "transparent"},
            **{"fillStyle": "solid", "strokeWidth": 1, "strokeStyle": "solid", "roughness": 0},
            **{"opacity": 100, "groupIds": self.groups(cell), "frameId": self.level.id},
            **{"index": None, "roundness": None, "seed": 1, "version": 1, "versionNonce": 0},
            **{"isDeleted": False, "boundElements": [], "updated": 1, "created": 1},
            **{"link": None, "locked": False},
            **more,
        }
        return one if self.bare or not id_ else {**one, "customData": {"sketchif": name}}

    def shape(self, one):
        """A cell with a fill or a line, and the words in it."""
        at, (w, h), style = self.corner(one.id), one.at[2:], one.style
        link = {"link": f"{LINK}{one.opens}"} if one.opens else {}
        if one.dress:
            self.box(one, at, link)
        elif "fillColor" in style:
            self.out.append(self.element(one.id, "rectangle", at, (w, h), **_drawn(style), **link))
        if one.column is not None:
            self.words(one.id, one.column, "\n".join(one.column), style, at, w, style["fontSize"])
        elif one.text:
            self.lines(one, at, {} if "fillColor" in style else link)

    def box(self, one, at, link):
        """A box. A form that Excalidraw doesn't have is a picture, with a box around it that nobody
        sees, because arrows and moves need one."""
        dress, look, (x, y), (w, h) = one.dress, self.look, at, one.at[2:]
        home = dress.box
        rect = {**_drawn(one.style), **link, "roughness": self.rough}
        over, own = dress.over, look["shape"] == "round" and dress.round <= min(w, h) / 4
        if own:
            if dress.behind:
                self.image(f"shadow:{one.id[5:]}", picture(dress.behind, home, 16), at, (w, h), 16)
            if hand := HAND.search(over):
                over = HAND.sub("", over)
                rect |= {"strokeColor": hand[1], "strokeWidth": float(hand[2])}
        else:
            over = f"{dress.behind}{dress.plate}{over}"
            rect |= {"strokeColor": "transparent", "backgroundColor": "transparent"}
        self.out.append(self.element(one.id, "rectangle", at, (w, h), **rect))
        if not over:
            return
        small = own and look["side"] in ("badge", "plain") and look["edge"] in NATIVE
        if small and not one.style["spacingBottom"]:  # only a sign, so its picture is small
            sign = Box(home.x + 6, home.y + h / 2 - 26, 46, 52)
            self.image(
                f"mark:{one.id[5:]}", picture(over, sign, 0), (x + 6, y + h / 2 - 26), (46, 52)
            )
        else:
            self.image(f"mark:{one.id[5:]}", picture(over, home, 16), at, (w, h), 16)

    def image(self, id_, address, at, size, air=0):
        """A picture. Equal ones share a file, and its name says what is in it, because the browser
        remembers files by their names."""
        file = _hash(address)
        self.files[file] = {
            "mimeType": address[5 : address.index(";")],
            **{"id": file, "dataURL": address, "created": 1},
        }
        at, size = (at[0] - air, at[1] - air), (size[0] + 2 * air, size[1] + 2 * air)
        more = {"fileId": file, "status": "saved", "scale": [1, 1], "crop": None}
        self.out.append(self.element(id_, "image", at, size, **more))

    def lines(self, one, at, link):
        """The words of a cell, each line in letters of its own."""
        style, (w, h) = one.style, one.at[2:]
        size = style["fontSize"]
        # There are no bold letters, so what is bold elsewhere is a little bigger.
        size += 1 if style["fontStyle"] and size < 16 else 0
        rows = [("name", one.text, one.rows or [one.text], size, style)]
        for each in one.more:
            own = {**style, "fontColor": each.colour, "fontFamily": each.font}
            rows.append((each.what, each.text, each.rows, each.size, own))
        high = [
            HIGH.get(what, size * 1.2) if one.dress else size * 1.25 for what, *_, size, _ in rows
        ]
        gaps = [FACT_GAP if what == "fact" else 0 for what, *_ in rows]
        tall = sum(gaps) + sum(len(row[2]) * line for row, line in zip(rows, high, strict=True))
        top = at[1] + style.get("spacingTop", 0)
        if style.get("verticalAlign") != "top":
            top += (h - style.get("spacingTop", 0) - style.get("spacingBottom", 0) - tall) / 2
        left = at[0] + style.get("spacingLeft", 0)
        wide = w - style.get("spacingLeft", 0) - style.get("spacingRight", 0)
        for (what, text, cut, size, own), line, gap in zip(rows, high, gaps, strict=True):
            top += gap
            self.words(f"{one.id}/{what}", cut, text, own, (left, top), wide, size, line, link)
            top += len(cut) * line

    def words(self, id_, rows, text, style, at, wide, size, line=None, link=None, **more):
        """A text. `rows` is what stands there, and `text` the same words before they were cut."""
        line = line or 18
        font = FIXED if re.search("mono|courier", style["fontFamily"], re.I) else PLAIN
        more = {
            **{"strokeColor": style["fontColor"], **(link or {})},
            **{"text": "\n".join(rows), "originalText": text, "fontSize": size},
            **{"fontFamily": font, "baseFontSize": None, "lineHeight": line / size},
            **{"textAlign": style.get("align", "center"), "verticalAlign": "top"},
            **{"containerId": None, "autoResize": False, "labelPosition": None},
            **more,
        }
        self.out.append(self.element(id_, "text", at, (wide, len(rows) * line), **more))

    def arrow(self, one):
        """An arrow, bound to its boxes. It bends by itself when people move one of them."""
        style, (dx, dy) = one.style, self.corner(one.parent)
        way = [(x + dx, y + dy) for x, y in one.way]
        x, y = way[0]
        points = [[a - x, b - y] for a, b in way]
        straight = all(a == c or b == d for (a, b), (c, d) in zip(way, way[1:], strict=False))
        size = [max(p[n] for p in points) - min(p[n] for p in points) for n in (0, 1)]
        ends = [
            {
                "elementId": self.name(box),
                "fixedPoint": [style[f"{end}X"], style[f"{end}Y"]],
                "mode": "orbit",
            }
            for box, end in ((one.start, "exit"), (one.end, "entry"))
        ]
        more = {
            **{"strokeColor": style["strokeColor"], "strokeWidth": style["strokeWidth"]},
            **{"strokeStyle": "dashed" if style["dashed"] else "solid", "roughness": self.rough},
            **{"points": points, "startBinding": ends[0], "endBinding": ends[1]},
            "startArrowhead": "triangle" if style["startArrow"] != "none" else None,
            "endArrowhead": "triangle",
            "elbowed": straight,
        }
        if straight:
            more |= {"fixedSegments": None, "startIsSpecial": None, "endIsSpecial": None}
        # An arrow belongs to the group that has both of its boxes.
        element = self.element(one.id, "arrow", (x, y), size, **more)
        element["groupIds"] = self.groups(one.parent)
        self.out.append(element)
        for box in {one.start: 0, one.end: 0}:
            self.bound.setdefault(self.name(box), []).append({"id": element["id"], "type": "arrow"})
        if one.text:
            at, right, down = one.spot
            along = (at + 1) / 2
            (a, b), wide = _point(way, along), _wide(one.text)
            spot = (a + right - wide / 2, b + down - 8)
            more = {"verticalAlign": "middle", "containerId": element["id"], "autoResize": True}
            id_, size = f"{one.id}/name", style["fontSize"]
            self.words(
                *(id_, [one.text], one.text, style, spot, wide, size, 16),
                **{**more, "labelPosition": along},
            )
            self.out[-1]["groupIds"] = element["groupIds"]
            self.bound[element["id"]] = [{"id": self.name(id_), "type": "text"}]


def _drawn(style):
    """The fill and the line of a cell in the words of Excalidraw. It has no line of no width, and
    round corners up to a quarter of the shorter side."""
    line, fill = (
        style[name].replace("none", "transparent") for name in ("strokeColor", "fillColor")
    )
    wide, round_ = style.get("strokeWidth", 1), style.get("arcSize", 0) / 2
    dash = {"dashed": "dotted" if style.get("dashPattern") == "3 5" else "dashed"}
    return {
        **{"strokeColor": line if wide else "transparent", "backgroundColor": fill},
        "strokeWidth": wide or 1,
        "strokeStyle": dash["dashed"] if style.get("dashed") else "solid",
        "roundness": {"type": 3, "value": round_} if round_ else None,
    }


def _point(way, along):
    """The point of a way that is so far along it, from 0 to 1."""
    long = [abs(c - a) + abs(d - b) for (a, b), (c, d) in zip(way, way[1:], strict=False)]
    left = sum(long) * along
    for (a, b), (c, d), much in zip(way, way[1:], long, strict=False):
        if left <= much and much:
            return a + (c - a) * left / much, b + (d - b) * left / much
        left -= much
    return way[-1]


def _wide(text):
    """How wide words on an arrow are. Too much is better than too little, because Excalidraw cuts
    off the rest."""
    return sum(12.6 if char >= "\u2e80" else 9.5 if char in BROAD else 6.9 for char in text)


def _hash(text):
    """A short name that says what is in a text: FNV-1a, two times with another start."""
    out = ""
    for start in (0x811C9DC5, 0x01000193):
        for char in text:
            start = (start ^ ord(char)) * 0x01000193 & 0xFFFFFFFF
        out += f"{start:08x}"
    return out


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _numbers(value):
    """Every number as the page writes it: at most four places, and no ".0"."""
    if isinstance(value, dict):
        return {name: _numbers(one) for name, one in value.items()}
    if isinstance(value, list | tuple):
        return [_numbers(one) for one in value]
    if isinstance(value, float):
        value = math.floor(value * 10000 + 0.5) / 10000
        return int(value) if value.is_integer() else value
    return value
