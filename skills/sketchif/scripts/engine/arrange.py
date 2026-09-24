# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Places for a whole new drawing, group by group, from the inside out.

Each group tries both directions, and the arrows are guessed with straight lines.
"""

from dataclasses import dataclass
from itertools import pairwise, product

from .place import (
    GROUP_PAD,
    GROUP_TITLE,
    KIND_SIZE,
    LABEL_SIZE,
    UNIT,
    Box,
    keep,
    mean,
    part_size,
    up,
)
from .text import width

FLOWS = ("right", "down")
MOST_FREE_GROUPS = 5
SWAPS = 600
MOST = 4
# What makes a picture hard to read.
PAGE, TANGLE, BLOCKED = 8, 3, 2


def arrange(drawing, room=0):
    """Give every part a Box. A larger `room` leaves more space for arrows and labels."""
    sizes = {id_: part_size(part) for id_, part in drawing.parts.items()}
    if any(id_ in drawing.places for id_ in sizes):
        return keep(drawing, sizes)
    plan = _Plan(drawing, sizes, room)
    outer = [scope.id for scope in reversed(plan.scopes)][:MOST_FREE_GROUPS]
    ways = product(FLOWS, repeat=len(outer))
    tries = [plan.lay(dict(zip(outer, way, strict=True))) for way in ways]
    tries.sort(key=lambda one: one.guess)
    tries = [plan.improve(one, SWAPS // MOST) for one in tries[:MOST]]
    return min(tries, key=lambda one: one.guess).boxes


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
        self.sizes, self.room = sizes, room
        self.links = [(link.start, link.end) for link in drawing.links.values()]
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
            (chain(link.start), chain(link.end), width(link.name, LABEL_SIZE))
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
            rows, near = _rows(items, ties, rank)
            title = width(drawing.groups[id_].name, KIND_SIZE) + 2 * GROUP_PAD if id_ else 0
            self.scopes.append(
                _Scope(id_, parts, inner, ties, rank, near, _untangle(rows, near), title)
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

    def guess(self, boxes):
        """How hard this will be to read, measured with straight lines, because that is fast."""
        return self._ways(boxes, self.links) + self._page(boxes) + self._tangles(boxes)

    def _ways(self, boxes, links):
        """Long ways, and ways to the left."""
        far = back = 0
        for a, b in links:
            (ax, ay), (bx, by) = boxes[a].middle, boxes[b].middle
            far += abs(ax - bx) + abs(ay - by)
            back += max(0, ax - bx)
        return far / 600 + back / 500

    def _page(self, boxes):
        every = boxes.values()
        wide = max(b.right for b in every) - min(b.x for b in every)
        high = max(b.bottom for b in every) - min(b.y for b in every)
        return PAGE * page_size(wide, high)

    def _tangles(self, boxes):
        """Crossings, and lines through a box."""
        spots = {id_: box.middle for id_, box in boxes.items()}
        lines, total = [], 0
        for a, b in self.links:
            (ax, ay), (bx, by) = spots[a], spots[b]
            for c, d, cx, cy, dx, dy in lines:
                if not {a, b} & {c, d} and _cut(ax, ay, bx, by, cx, cy, dx, dy):
                    total += TANGLE
            for id_, box in boxes.items():
                if id_ not in (a, b) and (
                    _cut(ax, ay, bx, by, box.x, box.y, box.right, box.bottom)
                    or _cut(ax, ay, bx, by, box.right, box.y, box.x, box.bottom)
                ):
                    total += BLOCKED
            lines.append((a, b, ax, ay, bx, by))
        return total


def page_size(wide, high):
    """1 is a page that fills a normal screen."""
    return max(wide / 1160, high / 800, 0.6) + wide * high / 4e6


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


def _rows(items, forward, rank):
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


def _untangle(rows, near):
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
