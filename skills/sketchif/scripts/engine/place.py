# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Boxes, how big they are, and the ones that already have a place.

Every number is a multiple of UNIT, so arrows can use the same grid. Saved places are
kept, and a new part takes a free spot near its neighbours. `arrange.py` places a whole
new drawing.
"""

import math
from dataclasses import dataclass, replace
from itertools import combinations

from . import counts
from .rules import RULES
from .runs import numbers
from .text import width, wrap
from .words import is_rtl, say

UNIT = 12
NAME_SIZE, KIND_SIZE, LABEL_SIZE, TITLE_SIZE = 15, 12.5, 12.5, 14
NAME_LINE, KIND_LINE = 18, 16
TILE, MARK_ROOM, PAD, SCREEN_BAR = 48, 60, 14, 12
MORE_ROOM = {"queue": 24, "person": 12}
FACT_SIZE, FACT_LINE, FACT_GAP, FACT_LINES = 12, 16, 6, 2
TEXT_LIMIT, FACT_LIMIT = 150, 175
SIZES = 2  # goes up when boxes get bigger, so that an old page can make room for them once
GROUP_PAD, GROUP_TITLE, NUMBER = 24, 36, 22
TITLE_TOP, TITLE_HIGH = 9, 15  # above the marks of the parts below it


@dataclass(frozen=True)
class Box:
    """A rectangle in the drawing."""

    x: int
    y: int
    w: int
    h: int

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def middle(self):
        return self.x + self.w / 2, self.y + self.h / 2

    def grow(self, by):
        """The same box with a border of free space around it."""
        return Box(self.x - by, self.y - by, self.w + 2 * by, self.h + 2 * by)

    def hits(self, other):
        """True when two boxes share some area."""
        return (
            self.x < other.right
            and other.x < self.right
            and self.y < other.bottom
            and other.y < self.bottom
        )


def part_text(part):
    """The lines of a part: its name, then its kind."""
    return wrap(part.name, NAME_SIZE, TEXT_LIMIT), wrap(
        part.kind, KIND_SIZE, TEXT_LIMIT
    ) if part.kind else []


def part_fact(part, show):
    """The lines of the one fact that every box shows. A long fact is cut."""
    fact = next((f for f in part.facts if show and f.name == show), None)
    if not fact:
        return []
    lines = wrap(fact.value or say("draw_fact", x=fact.name), FACT_SIZE, FACT_LIMIT)
    if len(lines) > FACT_LINES:
        last = lines[FACT_LINES - 1]
        while width(f"{last}…", FACT_SIZE) > FACT_LIMIT:
            last = last[:-1].rstrip()
        lines = [*lines[: FACT_LINES - 1], f"{last}…"]
    return lines


def words_high(part, show=""):
    """How high the words of a part are, with the free space around them. Reasons stand below."""
    names, kinds = part_text(part)
    fact = part_fact(part, show)
    tall = 2 * PAD + len(names) * NAME_LINE + len(kinds) * KIND_LINE
    tall += FACT_GAP + len(fact) * FACT_LINE if fact else 0
    tall += SCREEN_BAR if part.mark == "screen" else 0
    return up(max(72, tall), 24)


def part_size(part, show=""):
    """The size that a part needs for its text."""
    names, kinds = part_text(part)
    fact = part_fact(part, show)
    text = max(
        [width(line, NAME_SIZE) for line in names]
        + [width(line, KIND_SIZE) for line in kinds]
        + [width(line, FACT_SIZE) for line in fact]
    )
    right, below = counts.room(part)
    wide = MARK_ROOM + max(text + right, counts.reasons_width(part)) + PAD
    wide += MORE_ROOM.get(part.mark, 0)
    across, down = RULES["bigger"].get(part.more.get("size"), (0, 0))
    return up(max(168, wide), 24) + across, up(words_high(part, show) + below, 24) + down


def label_width(name, steps=0):
    """The room for the words on an arrow, with a number for each step of the main run."""
    return int(width(name, LABEL_SIZE)) + 20 + NUMBER * steps if name or steps else 0


def title_width(name):
    """The room that a group's name needs, with the little square before it."""
    return 19 + width(name, TITLE_SIZE)


def title_box(border, name):
    """Where the name of a group stands. A long one gets smaller, so it never leaves the group."""
    x = border.x + GROUP_PAD
    return Box(x, border.y + TITLE_TOP, min(title_width(name), border.right - 5 - x), TITLE_HIGH)


def group_boxes(drawing, boxes):
    """The border of every group that has parts, outermost first."""
    children = {id_: [] for id_ in drawing.groups}
    for group in drawing.groups.values():
        if group.group:
            children[group.group].append(group.id)
    found = {}

    def border(id_):
        inside = [boxes[p.id] for p in drawing.parts.values() if p.group == id_ and p.id in boxes]
        inside += [box for child in children[id_] if (box := border(child))]
        if not inside:
            return None
        x, y = min(b.x for b in inside) - GROUP_PAD, min(b.y for b in inside) - GROUP_TITLE
        right, bottom = (
            max(b.right for b in inside) + GROUP_PAD,
            max(b.bottom for b in inside) + GROUP_PAD,
        )
        title = up(title_width(drawing.groups[id_].name) + 2 * GROUP_PAD, UNIT)
        found[id_] = Box(x, y, max(right - x, title), bottom - y)
        return found[id_]

    for id_, group in drawing.groups.items():
        if group.group is None:
            border(id_)
    return dict(sorted(found.items(), key=lambda item: -item[1].w * item[1].h))


def up(value, step):
    """The next multiple of `step`."""
    return math.ceil(value / step) * step


def mean(values, otherwise):
    return sum(values) / len(values) if values else otherwise


def keep(drawing, sizes):
    """Keep every saved place, and find a free spot for each new part. Where people read from right
    to left, all of this happens in the mirror, and `compose` turns the result back."""
    if is_rtl():
        places = {k: [-at[0] - sizes[k][0], *at[1:]] for k, at in drawing.places.items()}
        drawing = replace(drawing, places=places)
    boxes, late = {}, []
    places = stretched(drawing, sizes)
    by_hand = {id_ for id_, place in drawing.places.items() if len(place) > 2}
    for id_ in sorted(places, key=lambda id_: id_ not in by_hand):
        x, y = places[id_]
        box = Box(x, y, *sizes[id_])
        if any(box.hits(other) for other in boxes.values()):
            late.append(id_)
        else:
            boxes[id_] = box
    waiting = late + [id_ for id_ in sizes if id_ not in drawing.places]
    while waiting:
        id_ = max(waiting, key=lambda n: (n in late, len(_friends(drawing, n) & boxes.keys())))
        waiting.remove(id_)
        boxes[id_] = _free_spot(drawing, id_, sizes[id_], boxes)
    return boxes


def stretched(drawing, sizes):
    """The saved places on the grid. A page from before the boxes grew is stretched once."""
    factor = 1
    while True:
        places = {
            id_: tuple(round(v * factor / UNIT) * UNIT for v in place[:2])
            for id_, place in drawing.places.items()
        }
        boxes = [Box(*places[id_], *sizes[id_]) for id_ in places]
        tight = any(a.grow(36).hits(b) for a, b in combinations(boxes, 2))
        if not tight or drawing.sizes >= SIZES or factor > 3:
            return places
        factor += 0.125


def _friends(drawing, id_):
    return {
        link.end if link.start == id_ else link.start
        for link in drawing.links.values()
        if id_ in (link.start, link.end)
    }


def _free_spot(drawing, id_, size, boxes):
    friends = [boxes[n] for n in _friends(drawing, id_) if n in boxes]
    home = [
        boxes[p.id]
        for p in drawing.parts.values()
        if p.id in boxes and p.group == drawing.parts[id_].group
    ]
    old = drawing.places.get(id_)
    around = friends or home or list(boxes.values())
    aim = (
        (old[0] + size[0] / 2, old[1] + size[1] / 2)
        if old
        else (mean([b.middle[0] for b in around], 0), mean([b.middle[1] for b in around], 0))
    )
    left, top = min(b.x for b in boxes.values()), min(b.y for b in boxes.values())
    right, bottom = max(b.right for b in boxes.values()), max(b.bottom for b in boxes.values())
    steps = numbers(drawing)
    words = max(
        (
            label_width(link.words, len(steps.get(link.key, ())))
            for link in drawing.links.values()
            if id_ in (link.start, link.end)
        ),
        default=0,
    )
    aside = max(0, up(words + 2 * GROUP_PAD, UNIT) - 48)
    best = None
    for x in range(left - size[0] - 96, right + 97, 2 * UNIT):
        for y in range(top - size[1] - 96, bottom + 97, 2 * UNIT):
            box = Box(x, y, *size)
            wide = Box(x - aside, y, size[0] + 2 * aside, size[1])
            if any(box.grow(48).hits(b) for b in boxes.values()) or any(
                wide.grow(48).hits(b) for b in friends
            ):
                continue
            cost = _reach(box, aim) + sum(_reach(box, f.middle) for f in friends) / max(
                len(friends), 1
            )
            cost += 2 * (
                max(0, left - x)
                + max(0, box.right - right)
                + max(0, top - y)
                + max(0, box.bottom - bottom)
            )
            if (best is None or cost < best[0]) and borders_ok(drawing, {**boxes, id_: box}):
                best = cost, box
    return best[1] if best else Box(right + 96, top, *size)


def _reach(box, point):
    return abs(box.middle[0] - point[0]) + abs(box.middle[1] - point[1])


def borders_ok(drawing, boxes, apart=0):
    """True when no stranger and no other group is inside a group's border."""
    borders = group_boxes(drawing, boxes)
    above = {None: set()}
    for group in drawing.groups:
        up_, seen = group, set()
        while up_ is not None:
            seen.add(up_)
            up_ = drawing.groups[up_].group
        above[group] = seen
    for group, border in borders.items():
        wide = border.grow(apart)
        for part, box in boxes.items():
            if group not in above[drawing.parts[part].group] and wide.hits(box):
                return False
        for name, box in borders.items():
            if (
                name != group
                and group not in above[name]
                and name not in above[group]
                and wide.hits(box)
            ):
                return False
    return True
