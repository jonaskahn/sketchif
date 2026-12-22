# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What a reader finds in a file of another tool: one plain shape for all of them.

It says what is there and decides nothing. `bring.py` does that. `own` is the id that Sketchif gave
to a thing before the file went out, and None for everything that people added there.
"""

import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field

from .model import DrawingError
from .words import say

MOST_BYTES = 5 * 1024 * 1024
MOST_THINGS = 1500
# The names of fields that mean something else in a file.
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


@dataclass
class Thing:
    """A box, or a frame around boxes. `lines` are its words, `group` is the id of the frame around
    it, and `holds` the level that it opens. `facts` is None in a format that can't show any.
    `home` is the level where it was when the file went out."""

    id: str
    lines: list[str]
    x: float
    y: float
    w: float
    h: float
    own: str | None = None
    group: str | None = None
    holds: str | None = None
    facts: dict[str, str] | None = None
    mark: str = "work"
    fill: str | None = None
    home: str | None = None

    def around(self, other):
        """True when this one lies fully around the other."""
        return (
            self.x <= other.x
            and self.y <= other.y
            and other.x + other.w <= self.x + self.w
            and other.y + other.h <= self.y + self.h
            and self.w * self.h > other.w * other.h
        )


@dataclass
class Arrow:
    """An arrow between two boxes. `leaves` and `enters` are boxes inside those two. `waits` is
    None when nobody can tell."""

    id: str
    start: str
    end: str
    label: str = ""
    own: str | None = None
    facts: dict[str, str] | None = None
    waits: bool | None = None
    leaves: str | None = None
    enters: str | None = None


@dataclass
class Level:
    """One drawing: a page of draw.io or a frame of Excalidraw. `own` is "" for the big one of ours,
    and the id of a smaller one. `words` has other texts of ours, like the name of the run."""

    id: str
    title: str = ""
    own: str | None = None
    question: str | None = None
    things: dict[str, Thing] = field(default_factory=dict)
    groups: dict[str, Thing] = field(default_factory=dict)
    arrows: list[Arrow] = field(default_factory=list)
    words: dict[str, str] = field(default_factory=dict)
    left: Counter = field(default_factory=Counter)
    loose: list[str] = field(default_factory=list)  # arrows of ours with an end that hangs free


@dataclass
class Found:
    """All levels, the first one in front, and the copy of the data when the file has one."""

    levels: dict[str, Level]
    copy: dict | None = None
    # The file is one of ours, but the copy was left out or deleted there.
    bare: bool = False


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


def said(fact, says=None):
    """A fact in one line, with its source. `says` has the words of the file, which can be in
    another language than ours."""
    says = says or words_of_facts()
    value = fact.value or says["unknown"]
    return says["from"].replace("{x}", value).replace("{y}", fact.source) if fact.source else value


def words_of_facts():
    """The words around a fact in a file."""
    return {"unknown": say("unknown"), "from": say("out_from", x="{x}", y="{y}")}


def line(text):
    """Words in one line, with single spaces."""
    return " ".join(str(text).split())


def read_copy(text):
    """The copy of the data in a file of ours."""
    try:
        copy = json.loads(text)
    except (ValueError, RecursionError, TypeError):
        copy = None
    good = isinstance(copy, dict) and isinstance(copy.get("data"), dict)
    if not good or not _all(copy.get("levels"), _sound):
        raise DrawingError(["The copy of the data in this file is broken, so nothing comes back."])
    return copy


def _sound(level):
    """What the copy says about one drawing: where it began, and each box with its place."""

    def spot(value):
        numbers = isinstance(value, list) and all(
            isinstance(one, int | float) and math.isfinite(one) for one in value
        )
        return numbers and len(value) == 2

    return (
        isinstance(level, dict)
        and spot(level.get("from"))
        and _all(level.get("places"), spot)
        and all(
            _all(level.get(name), lambda one: isinstance(one, str)) for name in ("fills", "facts")
        )
    )


def _all(table, good):
    return isinstance(table, dict) and all(map(good, table.values()))


def put_in_frames(level):
    """In a tool where a frame doesn't hold its boxes, a box belongs to the smallest frame that has
    its middle in it."""
    frames = sorted(level.groups.values(), key=lambda one: one.w * one.h)
    for one in [*level.things.values(), *level.groups.values()]:
        x, y = one.x + one.w / 2, one.y + one.h / 2
        one.group = next(
            (
                f.id
                for f in frames
                if f.w * f.h > one.w * one.h and f.x < x < f.x + f.w and f.y < y < f.y + f.h
            ),
            None,
        )


def frames_among(level, tied):
    """Turn boxes with other boxes on them into frames. `tied` are the ends of arrows: those stay
    boxes."""
    for id_, one in list(level.things.items()):
        free = one.own is None and id_ not in tied and not one.holds
        if free and any(one.around(other) for k, other in level.things.items() if k != id_):
            level.groups[id_] = level.things.pop(id_)
