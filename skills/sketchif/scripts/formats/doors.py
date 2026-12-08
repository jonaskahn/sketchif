# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The tags of a smaller drawing: where the big one comes in and goes out.

On the page, `inside.js` and `doors.js` make them. A file for another tool gets the same ones here.
"""

import math

from engine.place import Box, title_box
from engine.runs import main_run, touches
from engine.words import say

HIGH, GAP, AIR, STEP = 22, 7, 4, 6
LETTER, SIGN = 6.4, 26  # how wide one letter of a tag is, and the room of its arrow
WAYS = {"in": "from", "out": "door_out", "both": "door_both"}


def holders(drawing, id_):
    """Where the smaller drawing `id_` is used: [(id of the drawing around it, that one, part)]."""
    return [
        (up, one, part)
        for up, one in {None: drawing, **drawing.inner}.items()
        for part in one.parts.values()
        if part.inside == id_
    ]


def doors_of(drawing, id_, sheet):
    """The tags of a smaller drawing with their places: [{"part", "up", "way", "words", "at"}]."""
    found, small = {}, drawing.inner[id_]
    run = main_run(small)
    ends = (touches(run.steps[0], small)[0], touches(run.steps[-1], small)[-1]) if run else (0, 0)
    for up, one, part in holders(drawing, id_):
        for link in one.links.values():
            into = link.end == part.id
            if part.id not in (link.start, link.end):
                continue
            door = (link.enters or ends[0]) if into else (link.leaves or ends[1])
            other = one.parts[link.start if into else link.end].name
            if door in sheet.boxes:
                way = {"in"} if into else {"out"}
                way = {"in", "out"} if link.answer else way
                found.setdefault((door, other), (up, set()))[1].update(way)
    tags = [
        {
            "part": door,
            "up": up,
            "way": (way := "both" if len(ways) > 1 else min(ways)),
            "words": say(WAYS[way], x=other),
        }
        for (door, other), (up, ways) in found.items()
    ]
    wants = [(sheet.boxes[tag["part"]], SIGN + len(tag["words"]) * LETTER) for tag in tags]
    for tag, box in zip(tags, _placed(wants, small, sheet), strict=True):
        tag["at"] = [round(box.x), round(box.y), math.ceil(box.w), box.h]
    return tags


def _placed(wants, drawing, sheet):
    """The nearest free place for each tag, by the same rules as `place` in `doors.js`."""
    boxes, zones = list(sheet.boxes.values()), list(sheet.borders.values())
    taken, out = [*_busy(drawing, sheet), *boxes], []
    for box, wide in wants:
        best, far = None, 60
        while not best and far < 4000:
            for y in _steps(box.y, box.h, HIGH, far):
                for x in _steps(box.x, box.w, wide, far):
                    spot = Box(x, y, wide, HIGH)
                    cost = _cost(spot, box, boxes)
                    if cost is None or (best and cost >= best[0]) or not _free(spot, taken, zones):
                        continue
                    best = cost, spot
            far *= 2.5
        spot = best[1] if best else Box(box.x, box.bottom + GAP, wide, HIGH)
        taken.append(spot)
        out.append(spot)
    return out


def _cost(spot, box, boxes):
    """Under the box and at its left edge is the first choice. Nearer to another box, a tag seems to
    belong there. None: too near."""
    away = _apart(spot, box)
    if away < GAP:
        return None
    cost = away * 4 + (14 if spot.y < box.y else 0)
    if box.y - HIGH < spot.y < box.bottom:
        cost += 20 + abs(spot.y + HIGH / 2 - box.y - box.h / 2) * 0.3
    else:
        cost += abs(spot.x - box.x) * 0.15
    return cost + (120 if any(b is not box and _apart(spot, b) < away for b in boxes) else 0)


def _free(spot, taken, zones):
    """On nothing, and in a group or out of it, never half."""
    wide = spot.grow(AIR)
    return not any(wide.hits(one) for one in taken) and all(
        not wide.hits(zone)
        or (
            zone.x + AIR <= spot.x
            and spot.right <= zone.right - AIR
            and zone.y + AIR <= spot.y
            and spot.bottom <= zone.bottom - AIR
        )
        for zone in zones
    )


def _busy(drawing, sheet):
    """What a tag may not cover, apart from the boxes: their signs, the arrows, the words with their
    numbers, and the titles of the groups."""
    for box in sheet.boxes.values():
        yield Box(box.right - 18, box.y - 10, 28, 28)
        yield Box(box.right - 19, box.bottom - 18, 28, 28)
    for key, line in sheet.lines.items():
        for (a, b), (c, d) in zip(line, line[1:], strict=False):
            yield Box(min(a, c) - 2, min(b, d) - 2, abs(a - c) + 4, abs(b - d) + 4)
        yield from (Box(x - 14, y - 14, 28, 28) for x, y in (line[0], line[-1]))
        if key not in sheet.labels:
            x, y = middle(line)
            yield Box(x - 34, y - 14, 68, 28)
    for box in sheet.labels.values():
        yield Box(box.x - 24, box.y, box.w + 24, box.h)
    for id_, border in sheet.borders.items():
        title = title_box(border, drawing.groups[id_].name)
        yield Box(title.x - 9, title.y - 10, title.w + 15, 30)


def middle(line):
    """The point in the middle of an arrow."""
    left = sum(abs(a - c) + abs(b - d) for (a, b), (c, d) in zip(line, line[1:], strict=False)) / 2
    for (a, b), (c, d) in zip(line, line[1:], strict=False):
        long = abs(a - c) + abs(b - d)
        if left <= long and long:
            return a + (c - a) * left / long, b + (d - b) * left / long
        left -= long
    return line[-1]


def _steps(start, long, own, far):
    """Where a tag can begin along one side of a box: before it, beside it and after it."""
    first, last = start - own - GAP, start + long + GAP
    out = [first, last]
    for at in range(STEP, int(far) + 1, STEP):
        out += [first - at, last + at]
    out += [start - n * STEP for n in range(math.ceil((own + GAP) / STEP))]
    return out + [start + n * STEP for n in range(1, math.ceil((long + GAP) / STEP))]


def _apart(a, b):
    return math.hypot(max(0, b.x - a.right, a.x - b.right), max(0, b.y - a.bottom, a.y - b.bottom))
