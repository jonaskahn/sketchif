# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Places for a whole new drawing, group by group, from the inside out.

Nobody can know the best picture before the arrows are there. So this module makes a few
good ones, with the most promising first, and `compose.py` draws them and measures.
"""

import math
from dataclasses import dataclass
from itertools import pairwise, product

from .place import (
    GROUP_PAD,
    GROUP_TITLE,
    UNIT,
    Box,
    borders_ok,
    keep,
    label_width,
    mean,
    part_size,
    title_width,
    up,
)
from .runs import numbers

FLOWS = ("right", "down")
MOST_FREE_GROUPS = 5
SWAPS = 600
ROUNDS, FEW_ROUNDS, SOME, MANY = 8, 3, 20, 25
# What makes a picture hard to read. In `measure.py`, a crossing counts as 4.
TANGLE, BLOCKED, BENT, UNTIDY = 3, 2, 0.5, 0.15
PAGES = {"wide": (1160, 800, 8), "tall": (480, 3000, 30)}
ENOUGH, NEARLY = 0.05, 48
ASIDE = 60


def arrange(drawing, room=0):
    """The most promising places: {part id: Box}."""
    return arrangements(drawing, room, 1)[0]


def arrangements(drawing, room=0, most=4):
    """A few ways to place the parts. A larger `room` leaves more space for arrows and words."""
    sizes = {id_: part_size(part, drawing.show) for id_, part in drawing.parts.items()}
    if any(id_ in drawing.places for id_ in sizes):
        return [keep(drawing, sizes)]
    plan = _Plan(drawing, sizes, room)
    most = min(most, 6 if len(sizes) <= SOME else 4 if len(sizes) <= MANY else 2)
    outer = [scope.id for scope in reversed(plan.scopes)][:MOST_FREE_GROUPS]
    ways = product(FLOWS, repeat=len(outer))
    tries = [plan.lay(dict(zip(outer, way, strict=True))) for way in ways]
    tries.sort(key=lambda one: one.guess)
    tries = [plan.improve(one, SWAPS // most) for one in tries[:most]]
    tries.sort(key=lambda one: one.guess)
    return [plan.settle(one.boxes) for one in tries]


@dataclass
class _Scope:
    """A group, or the whole drawing, and the things that are directly inside it."""

    id: str | None
    parts: list[str]
    groups: list[str]
    ties: list[tuple]
    rank: dict
    near: dict
    rows: list
    title: float


@dataclass
class _Try:
    """One way to place everything. `spots` has the size and the inside of each scope."""

    flows: dict
    rows: dict
    spots: dict
    boxes: dict[str, Box]
    guess: float


class _Plan:
    def __init__(self, drawing, sizes, room):
        self.drawing, self.sizes, self.room = drawing, sizes, room
        self.links = [(link.start, link.end) for link in drawing.links.values()]
        steps, self.words = numbers(drawing), {}
        for link in drawing.links.values():
            ends = frozenset((link.start, link.end))
            words = label_width(link.words, len(steps.get(link.key, ())))
            self.words[ends] = max(self.words.get(ends, 0), words)
        self.parent = {g.id: g.group for g in drawing.groups.values()}
        self.scopes = []
        home = {p.id: p.group for p in drawing.parts.values()}

        def chain(id_):
            above, group = [id_], home[id_]
            while group is not None:
                above.append(group)
                group = self.parent[group]
            return [*above, None]

        chains = [
            (
                chain(link.start),
                chain(link.end),
                label_width(link.words, len(steps.get(link.key, ()))),
            )
            for link in drawing.links.values()
        ]

        def visit(id_):
            inner = [g for g in self.parent if self.parent[g] == id_ and visit(g)]
            parts = [part for part in home if home[part] == id_]
            items = [*parts, *inner]
            if not items:
                return False
            ties = []
            for a, b, words in chains:
                if id_ in a and id_ in b:
                    a, b = a[a.index(id_) - 1], b[b.index(id_) - 1]
                    if a != b:
                        ties.append((a, b, words))
            rank, ties = _ranks(items, ties)
            rows, near = rows_of(items, ties, rank)
            title = title_width(drawing.groups[id_].name) + 2 * GROUP_PAD if id_ else 0
            self.scopes.append(
                _Scope(id_, parts, inner, ties, rank, near, untangle(rows, near), title)
            )
            return True

        visit(None)

    def lay(self, flows, rows=None, old=None, scope=None):
        """Place everything. With `old`, only `scope` and what is around it is placed again."""
        rows = rows or {one.id: one.rows for one in self.scopes}
        spots, again = {}, {scope}
        for one in self.scopes:
            if old and one.id not in again:
                spots[one.id] = old.spots[one.id]
                continue
            again.add(self.parent.get(one.id))
            spots[one.id] = self._place(one, flows.get(one.id, "down"), rows[one.id], spots)
        boxes = {id_: Box(x, y, *self.sizes[id_]) for id_, (x, y) in spots[None][0].items()}
        return _Try(flows, rows, spots, boxes, self.guess(boxes))

    def _place(self, scope, flow, rows, spots):
        items = {id_: self.sizes[id_] for id_ in scope.parts}
        for id_ in scope.groups:
            _, wide, high = spots[id_]
            items[id_] = up(wide, 24), up(high, 24)
        flat = {}
        found = _layers(items, scope, flow, rows, self.room)
        for id_, (x, y) in found.items():
            if id_ in spots:
                x, y = x + GROUP_PAD, y + GROUP_TITLE
                flat.update({p: (x + a, y + b) for p, (a, b) in spots[id_][0].items()})
            else:
                flat[id_] = x, y
        wide = max(x + items[id_][0] for id_, (x, _) in found.items())
        high = max(y + items[id_][1] for id_, (_, y) in found.items())
        if scope.id is None:
            return flat, wide, high
        return flat, max(wide + 2 * GROUP_PAD, scope.title), high + GROUP_TITLE + GROUP_PAD

    def improve(self, best, budget):
        """Swap two neighbours in a row as long as the picture gets calmer."""
        better = True
        while better:
            better = False
            for scope in self.scopes:
                for level, row in enumerate(scope.rows):
                    for i in range(len(row) - 1):
                        if budget <= 0:
                            return best
                        budget -= 1
                        order = list(best.rows[scope.id][level])
                        order[i], order[i + 1] = order[i + 1], order[i]
                        rows = {**best.rows, scope.id: list(best.rows[scope.id])}
                        rows[scope.id][level] = order
                        now = self.lay(best.flows, rows, best, scope.id)
                        if now.guess < best.guess - 1e-9:
                            best, better = now, True
        return best

    def settle(self, boxes):
        """Swap parts and slide them closer together, while nothing gets in the way.

        A group moves as one thing, with everything that is inside it.
        """
        inside = {}
        for scope in self.scopes:
            inside[scope.id] = [*scope.parts, *(p for g in scope.groups for p in inside[g])]
        for _ in range(ROUNDS if len(boxes) <= MANY else FEW_ROUNDS):
            before = boxes
            for scope in reversed(self.scopes):
                for thing in (*scope.groups, *scope.parts):
                    if thing in scope.parts:
                        for other in scope.parts[scope.parts.index(thing) + 1 :]:
                            swap = _swapped(boxes, thing, other)
                            boxes = self._best(boxes, (thing, other), [swap])
                    parts = inside.get(thing, [thing])
                    others = [
                        inside.get(o, [o]) for o in (*scope.groups, *scope.parts) if o != thing
                    ]
                    ways = (_moved(boxes, parts, way) for way in self._pulls(boxes, parts, others))
                    boxes = self._best(boxes, parts, ways)
            if boxes is before:
                break
        return boxes

    def _best(self, boxes, parts, changes):
        """The first change that is calmer and leaves enough room, or else the old boxes."""
        links = [ends for ends in self.links if ends[0] in parts or ends[1] in parts]
        now, tangles = self._ways(boxes, links) + self._page(boxes) - ENOUGH, None
        for change in changes:
            after = {**boxes, **change}
            better = now - self._ways(after, links) - self._page(after)
            if tangles is None:
                tangles = self._tangles(boxes, parts)
            if better + tangles <= 0:
                continue
            limit = better + tangles
            if self._tangles(after, parts, limit) < limit and self._clear(after, change):
                return after
        return boxes

    def _pulls(self, boxes, parts, others):
        """Where a thing would like to go: level with a neighbour, a few steps away, or right
        beside something else."""
        ways = []
        for a, b in self.links:
            if (a in parts) == (b in parts):
                continue
            here, there = (boxes[a], boxes[b]) if a in parts else (boxes[b], boxes[a])
            x, y = there.middle[0] - here.middle[0], there.middle[1] - here.middle[1]
            for part in (1, 0.75, 0.5, 0.25):
                ways += [(_near(x * part), 0), (0, _near(y * part))]
        for steps in (8, 4, 2, -8, -4, -2):
            ways += [(steps * UNIT, 0), (0, steps * UNIT)]
        me = _around(boxes, parts)
        for other in others:
            it = _around(boxes, other)
            x, y = _near(it.middle[0] - me.middle[0]), _near(it.middle[1] - me.middle[1])
            ways += [(x, 0)] * (abs(x) <= NEARLY) + [(0, y)] * (abs(y) <= NEARLY)
            words = max(self.words.get(frozenset((p, q)), 0) for p in parts for q in other)
            aside = up(max(48, words and words + 48), UNIT) + self.room * 24
            above = 72 + self.room * 24
            ways += [
                (it.right + aside - me.x, y),
                (it.x - aside - me.right, y),
                (x, it.bottom + above - me.y),
                (x, it.y - above - me.bottom),
            ]
        return [way for way in dict.fromkeys(ways) if way != (0, 0)]

    def _clear(self, boxes, moved):
        """Is there room for arrows and words around everything that moved?"""
        more = self.room * 24
        for p, here in moved.items():
            for q, there in boxes.items():
                if q in moved and q <= p:
                    continue
                words = self.words.get(frozenset((p, q)))
                aside = 48 if words is None else max(72, words + 48)
                above = 60 if words is None else 72
                if (
                    max(there.x - here.right, here.x - there.right) < aside + more
                    and max(there.y - here.bottom, here.y - there.bottom) < above + more
                ):
                    return False
        return borders_ok(self.drawing, boxes, apart=36)

    def guess(self, boxes):
        """How hard this will be to read, measured with straight lines, because that is fast."""
        return self._ways(boxes, self.links) + self._page(boxes) + self._tangles(boxes, boxes)

    def _ways(self, boxes, links):
        """Long ways, ways against the reading direction, and ways that need a corner."""
        far = back = bent = 0
        tall = self.drawing.shape == "tall"
        for a, b in links:
            one, two = boxes[a], boxes[b]
            (ax, ay), (bx, by) = one.middle, two.middle
            wide, high = abs(ax - bx), abs(ay - by)
            far += wide + high
            if ay > by if tall else ax > bx:
                back += high if tall else wide
            if 2 * wide > min(one.w, two.w) and 2 * high > min(one.h, two.h):
                bent += 1
        return far / 600 + back / 500 + BENT * bent

    def _page(self, boxes):
        """A big page, and boxes that don't stand in rows and columns."""
        every = [(b.x, b.y, b.x + b.w, b.y + b.h) for b in boxes.values()]
        wide = max([b[2] for b in every]) - min([b[0] for b in every])
        high = max([b[3] for b in every]) - min([b[1] for b in every])
        rows = len({b[0] + b[2] for b in every}) + len({b[1] + b[3] for b in every})
        cost = page_size(wide, high, self.drawing.shape) + UNTIDY * rows
        if self.drawing.shape == "tall":
            # Every box that comes closer to the middle helps, not only the outermost one.
            middle = (max(b[2] for b in every) + min(b[0] for b in every)) / 2
            cost += sum(abs((b[0] + b[2]) / 2 - middle) for b in every) / ASIDE
        return cost

    def _tangles(self, boxes, moved, limit=math.inf):
        """Crossings, and lines through a box. Only the ones that have to do with `moved`.

        It stops counting at `limit`.
        """
        spots = {id_: (b.x + b.w / 2, b.y + b.h / 2) for id_, b in boxes.items()}
        mine, others = [], []
        for a, b in self.links:
            (ax, ay), (bx, by) = spots[a], spots[b]
            left, right = (ax, bx) if ax < bx else (bx, ax)
            top, bottom = (ay, by) if ay < by else (by, ay)
            line = a, b, ax, ay, bx, by, left, right, top, bottom
            (mine if a in moved or b in moved else others).append(line)
        around = [(id_, b.x, b.y, b.x + b.w, b.y + b.h) for id_, b in boxes.items()]
        total = 0
        for i, (a, b, ax, ay, bx, by, left, right, top, bottom) in enumerate(mine):
            if total >= limit:
                return total
            for table in (others, mine[:i]):
                for c, d, cx, cy, dx, dy, low_x, high_x, low_y, high_y in table:
                    if (
                        high_x > left
                        and low_x < right
                        and high_y > top
                        and low_y < bottom
                        and a != c
                        and a != d
                        and b != c
                        and b != d
                        and _cut(ax, ay, bx, by, cx, cy, dx, dy)
                    ):
                        total += TANGLE
        strangers = around if len(moved) == len(boxes) else [b for b in around if b[0] in moved]
        for table, blocks in ((mine, around), (others, strangers)):
            for a, b, ax, ay, bx, by, left, right, top, bottom in table:
                for id_, x, y, far_x, far_y in blocks:
                    if (
                        x < right
                        and far_x > left
                        and y < bottom
                        and far_y > top
                        and id_ != a
                        and id_ != b
                        and (
                            _cut(ax, ay, bx, by, x, y, far_x, far_y)
                            or _cut(ax, ay, bx, by, far_x, y, x, far_y)
                        )
                    ):
                        total += BLOCKED
        return total


def _around(boxes, parts):
    """One box around all of them, with a group's border when there are many."""
    if len(parts) == 1:
        return boxes[parts[0]]
    many = [boxes[p] for p in parts]
    x, y = min(b.x for b in many) - GROUP_PAD, min(b.y for b in many) - GROUP_TITLE
    right, bottom = max(b.right for b in many), max(b.bottom for b in many)
    return Box(x, y, right + GROUP_PAD - x, bottom + GROUP_PAD - y)


def _near(value):
    return round(value / UNIT) * UNIT


def _moved(boxes, parts, way):
    return {p: Box(boxes[p].x + way[0], boxes[p].y + way[1], boxes[p].w, boxes[p].h) for p in parts}


def _swapped(boxes, one, two):
    def at(box, there):
        x, y = there.middle
        return Box(_near(x - box.w / 2), _near(y - box.h / 2), box.w, box.h)

    return {one: at(boxes[one], boxes[two]), two: at(boxes[two], boxes[one])}


def page_size(wide, high, shape="wide"):
    """How much a page of this size costs. 1 is one that fills a normal screen, or a phone that
    people scroll."""
    across, down, weight = PAGES[shape]
    return weight * (max(wide / across, high / down, 0.6) + wide * high / 4e6)


def _cut(ax, ay, bx, by, cx, cy, dx, dy):
    one = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    two = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
    if one * two >= 0:
        return False
    one = (dx - cx) * (ay - cy) - (dy - cy) * (ax - cx)
    two = (dx - cx) * (by - cy) - (dy - cy) * (bx - cx)
    return one * two < 0


def _layers(items, scope, flow, rows, room):
    across = flow == "right"
    long = {id_: size[0 if across else 1] for id_, size in items.items()}
    side = {id_: size[1 if across else 0] for id_, size in items.items()}
    spots = _line_up(rows, scope.near, side, (48 if across else 60) + room * 24)
    result, offset = {}, 0
    for level, row in enumerate(rows):
        deep = max((long[n] for n in row if n in long), default=0)
        for n in row:
            if n in long:
                shift = up((deep - long[n]) / 2 - UNIT + 1, UNIT)
                result[n] = (offset + shift, spots[n]) if across else (spots[n], offset + shift)
        passing = [w for a, b, w in scope.ties if scope.rank[a] <= level < scope.rank[b]]
        words = max(passing, default=0) + 48 if across else 72
        offset += deep + up(max(72, words) + 12 * min(len(passing), 6) + room * 24, UNIT)
    return result


def _ranks(items, ties):
    after = {id_: [] for id_ in items}
    for a, b, _ in ties:
        after[a].append(b)
    state, backward = {}, set()

    def visit(n):
        state[n] = "open"
        for m in after[n]:
            if state.get(m) == "open":
                backward.add((n, m))
            elif m not in state:
                visit(m)
        state[n] = "done"

    targets = {b for _, b, _ in ties}
    for n in sorted(items, key=lambda n: n in targets):
        if n not in state:
            visit(n)
    forward = [(b, a, w) if (a, b) in backward else (a, b, w) for a, b, w in ties]
    rank = dict.fromkeys(items, 0)
    for _ in items:
        moved = False
        for a, b, _ in forward:
            if rank[b] <= rank[a]:
                rank[b], moved = rank[a] + 1, True
        if not moved:
            break
    for n in items:
        ahead = [rank[b] for a, b, _ in forward if a == n]
        if ahead and not any(b == n for _, b, _ in forward):
            rank[n] = min(ahead) - 1
    return rank, forward


def rows_of(items, forward, rank):
    """The things of each row, and their neighbours in the rows beside it. An arrow over several
    rows has a place in each of them."""
    rows = [[] for _ in range(max(rank.values()) + 1)]
    for n in items:
        rows[rank[n]].append(n)
    near = {n: ([], []) for n in items}
    for index, (a, b, _) in enumerate(forward):
        previous = a
        for level in range(rank[a] + 1, rank[b]):
            passing = ("pass", index, level)
            rows[level].append(passing)
            near[passing] = ([], [])
            near[previous][1].append(passing)
            near[passing][0].append(previous)
            previous = passing
        near[previous][1].append(b)
        near[b][0].append(previous)
    return rows, near


def untangle(rows, near):
    """The order in each row with the fewest crossings."""

    def tangles(order):
        seat = {n: i for row in order for i, n in enumerate(row)}
        total = 0
        for row in order:
            pairs = [(seat[n], seat[m]) for n in row for m in near[n][1]]
            total += sum(
                (a - c) * (b - d) < 0 for i, (a, b) in enumerate(pairs) for c, d in pairs[:i]
            )
        return total

    best, order = [list(row) for row in rows], [list(row) for row in rows]
    fewest = tangles(best)
    for turn in range(16):
        if not fewest:
            break
        down = turn % 2 == 0
        for row in order if down else reversed(order):
            seat = {n: i for r in order for i, n in enumerate(r)}
            row.sort(key=lambda n: mean([seat[m] for m in near[n][0 if down else 1]], seat[n]))
        now = tangles(order)
        if now < fewest:
            fewest, best = now, [list(row) for row in order]
    return best


def _line_up(order, near, side, gap):
    size = {n: side.get(n, UNIT) for row in order for n in row}
    friends = {n: near[n][0] + near[n][1] for n in size}
    apart = [[(size[a] + size[b]) / 2 + gap for a, b in pairwise(row)] for row in order]
    centre = {}
    for row in order:
        edge = 0
        for n in row:
            centre[n] = edge + size[n] / 2
            edge += size[n] + gap
    rows = list(zip(order, apart, strict=True))
    for turn in range(24):
        for row, steps in rows if turn % 2 else reversed(rows):
            wish = [
                sum([centre[m] for m in friends[n]]) / len(friends[n]) if friends[n] else centre[n]
                for n in row
            ]
            low, high = wish[:], wish
            for i, step in enumerate(steps):
                low[i + 1] = max(low[i + 1], low[i] + step)
            for i in reversed(range(len(steps))):
                high[i] = min(high[i], high[i + 1] - steps[i])
            for i, n in enumerate(row):
                centre[n] = (low[i] + high[i]) / 2
    start = min(centre[n] - size[n] / 2 for n in centre)
    spots = {}
    for row in order:
        edge = 0
        for n in row:
            spots[n] = max(edge, round((centre[n] - size[n] / 2 - start) / UNIT) * UNIT)
            edge = spots[n] + size[n] + gap - UNIT
    return spots
