# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Read a draw.io file into the plain shape of `found.py`. It decides nothing.

A file is only material: nothing in it runs, and no address in it is opened. The format is in
https://www.drawio.com/docs/reference/file-format/. A page can be packed (deflate, then base64), so
the limit for the size counts what comes out.
"""

import json
import math
import re
import zlib
from base64 import b64decode
from binascii import Error as NotBase64
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.etree import ElementTree as xml

from engine.found import (
    MOST_BYTES,
    MOST_THINGS,
    Arrow,
    Found,
    Level,
    Thing,
    frames_among,
    line,
)
from engine.model import DrawingError

PAGE = "data:page/id,"
# Cells of ours that only draw something. Their words are looked at, and nothing else.
FURNITURE = {
    *("sign", "title", "line", "run"),
    *("up", "dot", "mark", "icon", "count", "why", "reasons", "gate", "holds", "door", "way"),
}
KNOWN = {"id", "label", "placeholders", "placeholder", "tooltip", "link", "linkTarget", "tags"}
KNOWN |= {"note", "sketchif", "sketchif_level"}
MARKS = (("cylinder", "store"), ("datastore", "store"), ("umlactor", "person"), ("actor", "person"))


def read_drawio(text):
    """The levels of a draw.io file, and the copy of the data that ours have."""
    root = _parse(text)
    pages = [root] if root.tag == "mxGraphModel" else root.findall("diagram")
    if root.tag not in ("mxfile", "mxGraphModel") or not pages:
        raise DrawingError(["This is no draw.io file. Save it there as .drawio, not as a picture."])
    levels, copy, ours, left = {}, None, False, MOST_BYTES
    for n, page in enumerate(pages):
        id_ = page.get("id") or f"page-{n}"
        while id_ in levels:
            id_ += "'"
        model, left = _model(page, left)
        cells, about = _cells(model)
        ours |= any(key.startswith("part:") for key in cells)
        if about.get("sketchif") and copy is None:
            copy = _copy(about["sketchif"])
        own = about.get("sketchif_level")
        if own is not None and any(level.own == own for level in levels.values()):
            own = None  # somebody doubled this page
        level = _Reader(id_, page.get("name") or "", own, cells).level()
        folded = {key for key, one in cells.items() if one.folded}
        levels[id_] = level
        if own is None:
            _unfold(levels, level, folded)
    if sum(len(level.things) + len(level.groups) for level in levels.values()) > MOST_THINGS:
        raise DrawingError([f"This file has more than {MOST_THINGS} shapes. Take a smaller one."])
    return Found(levels, copy, ours and copy is None)


def _parse(text):
    if len(text.encode("utf-8", "replace")) > MOST_BYTES:
        raise DrawingError([_big()])
    if re.search(r"<!\s*(doctype|entity)", text, re.I):
        raise DrawingError(
            ["This file has a DOCTYPE. No draw.io file needs one, so it isn't read."]
        )
    try:
        return xml.fromstring(text.lstrip("\ufeff"))
    except (xml.ParseError, ValueError) as error:
        raise DrawingError([f"This draw.io file is broken: {error}."]) from error


def _big():
    return f"This file is too big. {MOST_BYTES // 1024 // 1024} MB is the limit, also unpacked."


def _model(page, left):
    """The model of a page, unpacked when it has to be, and what is left of the size."""
    model = page if page.tag == "mxGraphModel" else page.find("mxGraphModel")
    if model is not None:
        return model, left
    packed = "".join((page.text or "").split())
    if not packed:
        return xml.Element("mxGraphModel"), left
    try:
        opened = zlib.decompressobj(-15)
        raw = opened.decompress(b64decode(packed, validate=True), left + 1)
        if len(raw) > left:
            raise DrawingError([_big()])
        text = unquote(raw.decode("utf-8"), errors="strict")
    except (NotBase64, zlib.error, UnicodeDecodeError, ValueError) as error:
        if isinstance(error, DrawingError):
            raise
        raise DrawingError(["One page of this draw.io file can't be unpacked."]) from error
    return _parse(text), left - len(raw)


def _copy(text):
    try:
        copy = json.loads(text)
    except (ValueError, RecursionError):
        copy = None
    good = isinstance(copy, dict) and isinstance(copy.get("data"), dict)
    if not good or not isinstance(copy.get("levels"), dict):
        raise DrawingError(["The copy of the data in this file is broken, so nothing comes back."])
    return copy


class _Cell:
    """One cell with what it carries, from either of its two forms."""

    def __init__(self, id_, holder, cell):
        self.id = id_
        self.fields = dict(holder.attrib) if holder is not cell else {}
        self.style = _style(cell.get("style") or "")
        words = self.fields.get("label") if holder is not cell else cell.get("value")
        self.lines = _lines(words or "", "html" in self.style and self.style["html"] != "0")
        self.vertex, self.edge = cell.get("vertex") == "1", cell.get("edge") == "1"
        self.parent, self.source, self.target = map(cell.get, ("parent", "source", "target"))
        self.hidden, self.folded = cell.get("visible") == "0", cell.get("collapsed") == "1"
        place = cell.find("mxGeometry")
        place = {} if place is None else place
        self.x, self.y, self.w, self.h = (
            _number(place.get(k)) for k in ("x", "y", "width", "height")
        )
        self.kids = []

    @property
    def shape(self):
        return self.style.get("shape", next(iter(self.style), "")).lower()

    @property
    def link(self):
        address = self.fields.get("link", "")
        return address[len(PAGE) :].strip() if address.startswith(PAGE) else None

    @property
    def bare(self):
        """Words alone, or nothing at all."""
        plain = self.style.get("fillColor") == "none" and self.style.get("strokeColor") == "none"
        return "text" in self.style or (plain and "shape" not in self.style)


def _cells(model):
    """The cells of a page by id, and the fields of the page itself."""
    root, cells, about = model.find("root"), {}, {}
    for n, holder in enumerate(root if root is not None else ()):
        cell = holder if holder.tag == "mxCell" else holder.find("mxCell")
        if cell is None or holder.tag not in ("mxCell", "object", "UserObject"):
            continue
        id_ = holder.get("id") or f"cell-{n}"
        if id_ not in cells:
            cells[id_] = _Cell(id_, holder, cell)
            about = about or (dict(holder.attrib) if cell.get("parent") is None else {})
    for one in cells.values():
        if one.parent in cells:
            cells[one.parent].kids.append(one.id)
    return cells, about


class _Reader:
    """One page. `ours` is a page that Sketchif wrote."""

    def __init__(self, id_, name, own, cells):
        self.cells, self.ours = cells, own is not None
        self.out = Level(id_, line(name), own)
        self.places = {}

    def level(self):
        out, seen = self.out, set()
        arrows = [one for one in self.cells.values() if one.edge]
        self.tied = {end for one in arrows for end in (one.source, one.target)}
        for id_ in self.cells:
            self._vertex(self.cells[id_], seen)
        self._new_frames()
        if self.ours:
            self._words()
        for one in self.cells.values():
            if one.edge and not self._hidden(one):
                self._arrow(one)
        return out

    def _way(self, one):
        """The cells around one, from the inside to the outside. A circle ends."""
        way = []
        while one.parent in self.cells and one.parent not in way and len(way) < 100:
            way.append(one.parent)
            one = self.cells[one.parent]
        return way

    def _hidden(self, one):
        return one.hidden or any(self.cells[id_].hidden for id_ in self._way(one))

    def _furniture(self, one):
        return self.ours and one.id.partition(":")[0] in FURNITURE

    def _kind(self, one):
        """What a shape is here: a box, a group, or what it is called when it's left out."""
        name, inner = one.id.partition(":")[0], [self.cells[k] for k in one.kids]
        if self.ours and name in ("part", "group"):
            return name
        boxes = [k for k in inner if k.vertex and not k.bare and k.style.get("part") != "1"]
        listed = "childLayout" in one.style or one.shape in (
            "table",
            "tablerow",
            "partialrectangle",
        )
        if listed and one.shape != "swimlane":
            return "part"
        if listed and not any(k.id in self.tied for k in inner):
            return "part"  # a class or a table: its rows are words
        if boxes or one.style.get("container") == "1" or one.shape in ("swimlane", "group"):
            return "group" if one.lines or boxes else "empty frame"
        if one.id in self.tied:
            return "part"
        if one.shape == "image" or "image" in one.style:
            return "part" if one.lines else "picture"
        if one.bare or one.shape == "note":
            return "note"
        return "part" if one.lines else "shape without words"

    def _vertex(self, one, seen):
        if not one.vertex or one.id in seen or self._furniture(one):
            return
        seen.add(one.id)
        if self._hidden(one):
            self.out.left["hidden shape"] += 1
            return
        way = self._way(one)
        if any(self.cells[id_].edge for id_ in way[:1]):
            return  # the words of an arrow
        around = [id_ for id_ in way if self.cells[id_].vertex]
        if any(self._kind(self.cells[id_]) == "part" for id_ in around):
            # A row of a table, or something that somebody put on a box.
            if one.style.get("part") != "1" and (one.lines or not one.bare):
                self.out.left["note" if one.bare else "shape on a box"] += 1
            return
        kind = self._kind(one)
        if kind not in ("part", "group"):
            self.out.left[kind] += bool(one.lines) or kind != "note"
            return
        thing = self._thing(one, way)
        thing.group = next((id_ for id_ in around if self._kind(self.cells[id_]) == "group"), None)
        nameless = kind == "group" and not one.lines and not thing.own
        if nameless:
            return  # draw.io's own way to keep some shapes together
        (self.out.things if kind == "part" else self.out.groups)[one.id] = thing

    def _thing(self, one, way):
        x, y = one.x, one.y
        for id_ in way:
            if self.cells[id_].vertex:
                x, y = x + self.cells[id_].x, y + self.cells[id_].y
        kind, _, own = one.id.partition(":")
        known = next((mark for word, mark in MARKS if one.shape.startswith(word)), None)
        known = "question" if one.shape == "rhombus" else known or "work"
        return Thing(
            id=one.id,
            lines=one.lines,
            **{"x": x, "y": y, "w": one.w, "h": one.h},
            own=own if kind in ("part", "group") and own else None,
            holds=one.link,
            facts={k: v for k, v in one.fields.items() if k not in KNOWN},
            mark=known,
            fill=one.style.get("fillColor"),
        )

    def _box(self, id_):
        """The box that an arrow ends at: the shape itself, or the one that carries it."""
        way = [id_, *self._way(self.cells[id_])] if id_ in self.cells else []
        return next((k for k in way if k in self.out.things or k in self.out.groups), None)

    def _arrow(self, one):
        start, end = self._box(one.source), self._box(one.target)
        kind, _, own = one.id.partition(":")
        own = own if kind == "link" and self.ours else None
        if own and not (start in self.out.things and end in self.out.things):
            self.out.loose.append(own)
            return
        if not start or not end:
            self.out.left["loose line"] += 1
            return
        near = [self.cells[id_] for id_ in one.kids if self.cells[id_].vertex]
        words = one.lines + [text for other in near for text in other.lines]
        if one.style.get("endArrow") == "none" and one.style.get("startArrow", "none") != "none":
            start, end = end, start
        self.out.arrows.append(
            Arrow(
                id=one.id,
                start=start,
                end=end,
                label=line(" ".join(words)),
                own=own,
                facts={k: v for k, v in one.fields.items() if k not in KNOWN},
                waits=one.style.get("dashed") != "1" if self.ours else None,
            )
        )

    def _new_frames(self):
        """People often draw a plain box around others. That is a group too."""
        before = set(self.out.groups)
        frames_among(self.out, self.tied | {self._box(end) for end in self.tied})
        for id_ in set(self.out.groups) - before:
            frame = self.out.groups[id_]
            for one in [*self.out.things.values(), *self.out.groups.values()]:
                if one is not frame and one.group == frame.group and frame.around(one):
                    one.group = id_

    def _words(self):
        """The title and the other words of ours, as they are now."""
        for id_, one in self.cells.items():
            if self._furniture(one) and one.lines:
                self.out.words[id_] = "\n".join(one.lines)
        if title := self.cells.get("title"):
            self.out.words["tab"], self.out.title = self.out.title, (title.lines or [""])[0]
            self.out.question = line(" ".join(title.lines[1:]))


def _unfold(levels, level, folded):
    """In a file from elsewhere, a folded container is a drawing inside a box. An arrow to one of
    its shapes goes to the box, and the shape is its door."""
    for id_ in [key for key in level.groups if key in folded]:
        if id_ not in level.groups:
            continue  # it went into another one
        box = level.groups.pop(id_)
        inside = {
            key
            for table in (level.things, level.groups)
            for key in table
            if _under(level, key, id_)
        }
        small = Level(f"{level.id}/{id_}", line(" ".join(box.lines)))
        for table in ("things", "groups"):
            mine = getattr(level, table)
            setattr(small, table, {key: mine.pop(key) for key in list(mine) if key in inside})
        for one in [*small.things.values(), *small.groups.values()]:
            one.group = one.group if one.group != id_ else None
        for one in list(level.arrows):
            ends = one.start in inside, one.end in inside
            if all(ends):
                level.arrows.remove(one)
                small.arrows.append(one)
            elif ends[0]:
                one.start, one.leaves = id_, one.start
            elif ends[1]:
                one.end, one.enters = id_, one.end
        box.holds = small.id if small.things else box.holds
        level.things[id_] = box
        if small.things:
            levels[small.id] = small
            _unfold(levels, small, folded)


def _under(level, id_, group):
    """True when a shape is somewhere inside this container."""
    everything, seen = {**level.things, **level.groups}, set()
    while id_ in everything and id_ not in seen:
        seen.add(id_)
        id_ = everything[id_].group
        if id_ == group:
            return True
    return id_ == group


def _style(text):
    out = {}
    for one in text.split(";"):
        name, is_, value = one.partition("=")
        if name.strip():
            out[name.strip()] = value.strip() if is_ else ""
    return out


def _number(text):
    try:
        number = float(text or 0)
    except ValueError:
        return 0
    return number if math.isfinite(number) and abs(number) < 1e6 else 0


class _Words(HTMLParser):
    """The lines of a label that is written in HTML."""

    BREAKS = {"br", "div", "p", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "hr", "ul", "ol"}
    BREAKS |= {"table", "td", "th"}

    def __init__(self):
        super().__init__()
        self.lines, self.mute = [""], 0

    def handle_starttag(self, tag, attrs):
        self.mute += tag in ("style", "script")
        if tag in self.BREAKS:
            self.lines.append("")

    def handle_endtag(self, tag):
        self.mute -= tag in ("style", "script") and self.mute > 0
        if tag in self.BREAKS:
            self.lines.append("")

    def handle_data(self, data):
        if not self.mute:
            first, *more = data.split("\n")
            self.lines[-1] += first
            self.lines += more


def _lines(text, html):
    if html:
        words = _Words()
        words.feed(text)
        words.close()
        found = words.lines
    else:
        found = text.split("\n")
    return [one for one in map(line, found) if one]
