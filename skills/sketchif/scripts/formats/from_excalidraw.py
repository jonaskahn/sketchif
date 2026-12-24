# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Read an Excalidraw file into the plain shape of `found.py`. It decides nothing.

A file is only material: no address in it is opened and no picture is read. The fields are the ones
of `types.ts` in https://github.com/excalidraw/excalidraw, but anybody can write such a file, so
every value is looked at before it counts.

In a file of ours, each element says which one it is (`customData.sketchif`). Copies of an element
say the same, so only one of them is the old one: the one that still has its id.
"""

import json
import math
import re
from urllib.parse import parse_qs, urlsplit

from engine.found import (
    MOST_BYTES,
    MOST_THINGS,
    Arrow,
    Found,
    Level,
    Thing,
    frames_among,
    line,
    put_in_frames,
    read_copy,
)
from engine.model import DrawingError

OURS = re.compile(r"(drawing|in-([a-z0-9_-]+))(?:/(.+))?")
SHAPES = ("rectangle", "diamond", "ellipse", "image", "text", "stickynote", "embeddable", "iframe")
FRAMES, LINES = ("frame", "magicframe"), ("line", "draw", "freedraw")
BOXES = ("part:", "group:")
# Our cells that only draw something on a box. A copy of the box has copies of them.
WORDS = {"name", "question", "kind", "fact"}  # what the words in a shape are
SIGNS = {"mark", "shadow", "icon", "count", "why", "reasons", "gate", "holds"}
NEAR = 12  # how far an arrow that isn't bound can end from its box


def read_excalidraw(text):
    """The levels of an Excalidraw file, and the copy of the data that ours have."""
    return _Reader(_elements(text)).found()


def _elements(text):
    if len(text.encode("utf-8", "replace")) > MOST_BYTES:
        big = f"This file is too big. {MOST_BYTES // 1024 // 1024} MB is the limit."
        raise DrawingError([big])
    try:
        file = json.loads(text.lstrip("\ufeff"))
    except (ValueError, RecursionError) as error:
        why = getattr(error, "msg", "it can't be read")
        raise DrawingError([f"This Excalidraw file is broken: {why}."]) from error
    kind = file.get("type") if isinstance(file, dict) else None
    raw = file.get("elements") if kind in ("excalidraw", "excalidraw/clipboard") else None
    if not isinstance(raw, list):
        raise DrawingError(
            ["This is no Excalidraw file. Save it there as .excalidraw, not as a picture."]
        )
    found = {}
    for n, one in enumerate(raw):
        if isinstance(one, dict) and one.get("isDeleted") is not True:
            element = _Element(one, n)
            found.setdefault(element.id, element)
    return found


class _Element:
    """One element with the values that count here. A value of a wrong kind counts as none."""

    def __init__(self, raw, n):
        self.id, self.kind = _text(raw.get("id")) or f"element-{n}", _text(raw.get("type"))
        self.x, self.y, w, h = (_number(raw.get(name)) for name in ("x", "y", "width", "height"))
        self.w, self.h, self.raw = abs(w), abs(h), raw
        self.frame, self.container = _text(raw.get("frameId")), _text(raw.get("containerId"))
        groups = raw.get("groupIds")
        self.group = _text(groups[0]) if isinstance(groups, list) and groups else ""
        words = _text(raw.get("originalText")) or _text(raw.get("text"))
        self.lines = [one for one in map(line, words.split("\n")) if one]
        self.data = raw.get("customData") if isinstance(raw.get("customData"), dict) else {}
        said = OURS.fullmatch(_text(self.data.get("sketchif")) or self.id)
        self.name = said[0] if said else None
        # The level that it came from, and what it was there, like "part:api". Its words are "name",
        # "kind" and so on.
        self.level = (said[2] or "") if said else None
        cell = said[3] or "" if said else None
        # The number of a second arrow can have a "/" too, as in "a > b #read/write".
        head, _, tail = (cell or "").rpartition("/")
        named = self.kind == "text" and tail in WORDS
        self.cell, self.words = (head, tail) if named else (cell, "")
        self.first = False  # the old one of this name, and no copy of it

    def has(self, x, y, near=0):
        """True when a point is on it, or `near` it."""
        return (
            self.x - near <= x <= self.x + self.w + near
            and self.y - near <= y <= self.y + self.h + near
        )

    def under(self, other):
        """True when the middle of another one is on it."""
        return other is not self and self.has(other.x + other.w / 2, other.y + other.h / 2)

    @property
    def target(self):
        """The element that its link goes to."""
        try:
            asked = parse_qs(urlsplit(_text(self.raw.get("link"))).query)
        except ValueError:
            return None
        return asked.get("element", [None])[0]


class _Reader:
    """A whole file. First every shape gets its level, then `_Shapes` says what it is there, and
    then the arrows look for their boxes."""

    def __init__(self, elements):
        self.all, self.arrows = elements, [one for one in elements.values() if one.kind == "arrow"]
        named = {}
        for one in elements.values():
            if one.name:
                named.setdefault(one.name, []).append(one)
        self.named = {
            name: next((one for one in them if one.id == name), them[0])
            for name, them in named.items()
        }
        for one in self.named.values():
            one.first = True
        self.words = {}  # the texts that are bound to an element
        for one in elements.values():
            if one.container:
                self.words.setdefault(one.container, []).append(one)
        self.tied = {end for one in self.arrows for end in self.ends(one) if end}
        self.levels, self.frames = {}, {}
        self.box = {}  # the box or the group that an element belongs to: (level, id)

    def found(self):
        shapes = [one for one in self.all.values() if one.kind in SHAPES and not one.container]
        most = max(sum(one.name is None for one in shapes), len(self.arrows))
        if most > MOST_THINGS or len(self.all) > 20 * MOST_THINGS:
            raise DrawingError(
                [f"This file has more than {MOST_THINGS} shapes. Take a smaller one."]
            )
        self._levels()
        sorted_ = {id_: [] for id_ in self.levels}
        for one in shapes:
            sorted_[self.level_of(one)].append(one)
        for id_, level in self.levels.items():
            _Shapes(self, level, self.frames.get(id_), sorted_[id_]).read()
        for one in self.arrows:
            self._arrow(one)
        lines = sum(one.kind in LINES for one in self.all.values())
        self.left["free line"] += lines
        copies = (one.data.get("sketchif_copy") for one in self.frames.values())
        copy = next((one for one in copies if one is not None), None)
        ours = any((one.cell or "").startswith("part:") for one in shapes)
        return Found(self.levels, None if copy is None else read_copy(copy), ours and copy is None)

    @property
    def left(self):
        """What belongs to no level stands with the first one."""
        return next(iter(self.levels.values())).left

    # ---------- levels ----------

    def _levels(self):
        """Every frame of ours is a level. Another frame is one when a box opens it, or when it
        stands beside ours. All others are groups."""
        frames = [one for one in self.all.values() if one.kind in FRAMES]
        own = [one for one in frames if one.first and one.cell == ""]
        own.sort(key=lambda one: one.level != "")  # the big drawing in front
        opened = {self._target(one) for one in self.all.values()}
        if not own:
            self.levels["scene"] = Level("scene")
        for one in [*own, *(one for one in frames if one not in own)]:
            beside = own and not any(frame.under(one) for frame in own)
            if one in own or one.id in opened or beside:
                level = Level(one.id, line(_text(one.raw.get("name"))))
                level.own = one.level if one in own else None
                self.levels[one.id], self.frames[one.id] = level, one

    def _target(self, one):
        """The id of the element that a link goes to. In a pasted copy it has another one now."""
        id_ = one.target
        return self.named[id_].id if id_ not in self.all and id_ in self.named else id_

    def opens(self, one):
        """The level behind a shape."""
        id_ = self._target(one)
        return id_ if id_ in self.levels else None

    def level_of(self, one):
        """Its frame. An old shape that stands out of every frame is still in its own drawing, and a
        new one belongs to the nearest frame."""
        if one.frame in self.levels:
            return one.frame
        around = [(f.w * f.h, id_) for id_, f in self.frames.items() if f.under(one)]
        if around:
            return min(around)[1]
        if "scene" in self.levels:
            return "scene"
        home = [id_ for id_, level in self.levels.items() if one.first and level.own == one.level]
        return home[0] if home else min(self.frames, key=lambda id_: _apart(self.frames[id_], one))

    # ---------- arrows ----------

    def ends(self, one):
        """The elements at both ends of an arrow, or ""."""
        ties = [one.raw.get(name) for name in ("startBinding", "endBinding")]
        return [_text(tie.get("elementId")) if isinstance(tie, dict) else "" for tie in ties]

    def _arrow(self, one):
        """An arrow is where both of its boxes are."""
        ends = [self.box.get(id_) or self._near(one, n) for n, id_ in enumerate(self.ends(one))]
        kind, _, key = (one.cell or "").partition(":")
        home = next((level for level in self.levels.values() if level.own == one.level), None)
        old = one.first and kind == "link" and home is not None
        if None in ends or ends[0][0] != ends[1][0]:
            if old:
                home.loose.append(key)
            else:
                self.left["loose line" if None in ends else "arrow between two drawings"] += 1
            return
        level, (start, end), raw = self.levels[ends[0][0]], (id_ for _, id_ in ends), one.raw
        if raw.get("endArrowhead") is None and raw.get("startArrowhead") is not None:
            start, end = end, start
        words = [text for other in self.words.get(one.id, ()) for text in other.lines]
        ours = level.own is not None
        level.arrows.append(
            Arrow(
                id=one.id,
                start=start,
                end=end,
                label=line(" ".join(words)),
                own=key if old and level is home else None,
                waits=raw.get("strokeStyle") not in ("dashed", "dotted") if ours else None,
            )
        )

    def _near(self, one, last):
        """The box that a new arrow touches with an end that isn't bound, as people see it. An old
        one lost its box when somebody deleted that, and what lies there now is something else."""
        points = None if one.name else one.raw.get("points")
        point = points[-last] if isinstance(points, list) and points else None
        if not isinstance(point, list) or len(point) < 2:
            return None
        x, y = one.x + _number(point[0]), one.y + _number(point[1])
        found = [
            (one.w * one.h, id_, thing)
            for id_, level in self.levels.items()
            for thing in level.things
            if (one := self.all[thing]).has(x, y, NEAR)
        ]
        return min(found)[1:] if found else None


class _Shapes:
    """The shapes of one level: what is a box, what is a frame around boxes, and whose words are
    whose."""

    def __init__(self, file, level, frame, shapes):
        self.file, self.level, self.shapes = file, level, shapes
        self.left, self.origin = level.left, _origin(frame) if frame else (0, 0)
        self.loose = {}  # free texts that lie on a new shape

    def read(self):
        self._ours([one for one in self.shapes if one.cell is not None])
        self._new([one for one in self.shapes if one.cell is None])
        self._groups()
        level, words = self.level, self.level.words
        if level.own is not None and "title" in words:
            words["tab"], level.title = level.title, line(words["title"])
            level.question = line(words.get("title/question", ""))

    # ---------- what we wrote ----------

    def _ours(self, ours):
        boxes, texts = {}, {}
        for one in ours:
            if one.cell.startswith(BOXES) and not one.words:
                boxes.setdefault(one.cell, []).append(one)
        for one in ours:
            on_box = one.cell.startswith(BOXES)
            if home := self._home(one, boxes):
                self.file.box[one.id] = self.level.id, home.id
                if on_box:
                    texts.setdefault(home.id, {})[one.words] = one.lines
            if not on_box and one.first and one.level == self.level.own:
                key = one.cell if one.words in ("", "name") else f"{one.cell}/{one.words}"
                self.level.words[key] = "\n".join(one.lines)
        for one in (box for them in boxes.values() for box in them):
            self._box(one, texts.get(one.id, {}))

    def _home(self, one, boxes):
        """The box that some words or a sign stand on. A copy of a box is a group of its own with
        copies of its words, so the group says which box it is."""
        kind, _, id_ = one.cell.partition(":")
        cell = one.cell if one.words else ""
        cell = f"part:{id_}" if kind in SIGNS else f"group:{id_}" if kind == "dot" else cell
        there = boxes.get(cell, ())
        same = [box for box in there if one.group and box.group == one.group]
        return next(iter(same or [box for box in there if box.under(one)] or there), None)

    def _box(self, one, words):
        """A box or a group with its words. What somebody typed on top of them is a note, and the
        name only when the old one is gone."""
        typed, name = self._bound(one), words.get("name")
        self.left["note"] += bool(typed and name)
        lines = [*(name or typed or [""]), *words.get("kind", ()), *words.get("fact", ())]
        kind, _, own = one.cell.partition(":")
        thing = self._thing(one, lines)
        if one.first:
            thing.own, thing.home = own, one.level
        (self.level.things if kind == "part" else self.level.groups)[one.id] = thing

    def _bound(self, one):
        return [text for other in self.file.words.get(one.id, ()) for text in other.lines]

    def _thing(self, one, lines):
        for each in (one, *self.file.words.get(one.id, ())):
            self.file.box[each.id] = self.level.id, one.id
        fill = _text(one.raw.get("backgroundColor"))
        return Thing(
            id=one.id,
            lines=lines,
            **{"x": one.x - self.origin[0], "y": one.y - self.origin[1], "w": one.w, "h": one.h},
            holds=self.file.opens(one),
            mark="question" if one.kind == "diamond" else "work",
            fill=fill if fill != "transparent" else None,
        )

    # ---------- what people added ----------

    def _new(self, new):
        level, tied = self.level, self.file.tied
        old = [self.file.all[id_] for id_ in (*level.things, *level.groups)]
        texts = [one for one in new if one.kind == "text" and one.id not in tied]
        shapes = [one for one in new if one.kind != "text"]
        for one in sorted(texts, key=lambda one: (one.y, one.x)):
            self._words(one, shapes, old)
        boxes = [one for one in old if one.id in level.things]
        for one in new:
            if one in texts:
                continue
            lines = [
                *self._bound(one),
                *(text for t in self.loose.get(one.id, ()) for text in t.lines),
            ]
            if one.id in tied:
                level.things[one.id] = self._thing(one, lines or one.lines)
            elif any(box.under(one) for box in boxes):
                self.left["shape on a box"] += 1
            elif one.kind == "stickynote" or not lines:
                kinds = {"stickynote": "note", "image": "picture"}
                self.left[kinds.get(one.kind, "shape without words")] += 1
            else:
                level.things[one.id] = self._thing(one, lines)

    def _words(self, one, shapes, old):
        """A free text belongs to the smallest new shape under it, or to the only one in its group,
        like the name below an icon. Everything else is a note."""
        under = [shape for shape in (*shapes, *old) if shape.under(one)]
        home = min(under, key=lambda shape: shape.w * shape.h, default=None)
        mates = [shape for shape in shapes if one.group and shape.group == one.group]
        if home is None and len(mates) == 1:
            home = mates[0]
        if home is None or home in old or home.kind == "stickynote":
            self.left["note"] += 1
            return
        self.loose.setdefault(home.id, []).append(one)
        self.file.box[one.id] = self.level.id, home.id

    def _groups(self):
        """Frames of Excalidraw and plain boxes around others are groups. A group has one name, so
        other words in it are notes."""
        level = self.level
        frames_among(level, self.file.tied)
        for id_, one in level.groups.items():
            if one.own is None and id_ in self.loose:
                self.left["note"] += len(self.loose[id_]) - (not self._bound(self.file.all[id_]))
                one.lines = one.lines[:1]
        for one in self.file.all.values():
            name = line(_text(one.raw.get("name")))
            free = one.kind in FRAMES and one.id not in self.file.levels
            if free and name and self.file.level_of(one) == level.id:
                level.groups[one.id] = self._thing(one, [name])
        put_in_frames(level)


def _origin(frame):
    """Where the drawing begins now. A frame that people move takes everything along. One that they
    pull at its left or upper side doesn't, and then the other side is where it was."""
    was = frame.data.get("sketchif_at")
    if not isinstance(was, list) or len(was) != 6 or any(_number(one) != one for one in was):
        return frame.x, frame.y
    sides = zip((frame.x, frame.y), (frame.w, frame.h), was[:2], was[2:4], was[4:], strict=True)
    return tuple(
        (old if abs(long - before) > 1 and abs(now + long - old - before) < 1 else now) + begin
        for now, long, old, before, begin in sides
    )


def _apart(one, two):
    across = max(0, two.x - one.x - one.w, one.x - two.x - two.w)
    return math.hypot(across, max(0, two.y - one.y - one.h, one.y - two.y - two.h))


def _text(value):
    return value if isinstance(value, str) else ""


def _number(value):
    good = isinstance(value, int | float) and not isinstance(value, bool)
    return value if good and abs(value) < 1e6 else 0
