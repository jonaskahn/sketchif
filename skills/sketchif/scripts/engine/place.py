# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Where each box goes. Every number is a multiple of UNIT, so arrows can use the same grid.

A new drawing is arranged group by group, from the inside out. A drawing that already
has places keeps all of them, and a new part takes a free spot near its neighbours.
"""

import math
from dataclasses import dataclass

from .text import width, wrap

UNIT = 12
NAME_SIZE, KIND_SIZE, LABEL_SIZE = 14, 12, 12
NAME_LINE, KIND_LINE = 18, 16
MARK_ROOM, PAD = 44, 14
TEXT_LIMIT = 150
GROUP_PAD, GROUP_TITLE = 24, 36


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


def part_size(part):
    """The size that a part needs for its text."""
    names, kinds = part_text(part)
    text = max(
        [width(line, NAME_SIZE) for line in names] + [width(line, KIND_SIZE) for line in kinds]
    )
    tall = 2 * PAD + len(names) * NAME_LINE + len(kinds) * KIND_LINE
    return _up(max(144, MARK_ROOM + text + PAD), 24), _up(max(72, tall), 24)


def arrange(drawing, room=0):
    """Give every part a Box. A larger `room` leaves more space for arrows and labels."""
    sizes = {id_: part_size(part) for id_, part in drawing.parts.items()}
    if any(id_ in drawing.places for id_ in sizes):
        return _keep(drawing, sizes)
    options = [_nest(drawing, sizes, flow, room) for flow in ("right", "down")]
    return min(options, key=_awkward)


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
        title = _up(width(drawing.groups[id_].name, KIND_SIZE) + 2 * GROUP_PAD, UNIT)
        found[id_] = Box(x, y, max(right - x, title), bottom - y)
        return found[id_]

    for id_, group in drawing.groups.items():
        if group.group is None:
            border(id_)
    return dict(sorted(found.items(), key=lambda item: -item[1].w * item[1].h))


def _up(value, step):
    return math.ceil(value / step) * step


def _awkward(boxes):
    wide = max(b.right for b in boxes.values()) - min(b.x for b in boxes.values())
    tall = max(b.bottom for b in boxes.values()) - min(b.y for b in boxes.values())
    return max(wide / 1160, tall / 800, 0.6) + (wide * tall) / 4e6


def _nest(drawing, sizes, flow, room):
    owner = {p.id: p.group for p in drawing.parts.values()}
    parent = {g.id: g.group for g in drawing.groups.values()}

    def chain(part):
        up, steps = owner[part], [part]
        while up is not None:
            steps.append(up)
            up = parent[up]
        return [*steps, None]

    def inside(scope):
        items = {id_: sizes[id_] for id_ in owner if owner[id_] == scope}
        nested = {}
        for id_ in (g for g in parent if parent[g] == scope):
            spots, w, h = inside(id_)
            if spots:
                title = width(drawing.groups[id_].name, KIND_SIZE) + 2 * GROUP_PAD
                nested[id_] = spots
                items[id_] = (
                    _up(max(w + 2 * GROUP_PAD, title), 24),
                    _up(h + GROUP_TITLE + GROUP_PAD, 24),
                )
        ties = []
        for link in drawing.links.values():
            a, b = chain(link.start), chain(link.end)
            if scope in a and scope in b:
                a, b = a[a.index(scope) - 1], b[b.index(scope) - 1]
                if a != b:
                    ties.append((a, b, width(link.name, LABEL_SIZE)))
        spots = _layers(items, ties, flow, room)
        flat = {}
        for id_, (x, y) in spots.items():
            if id_ in nested:
                flat.update(
                    {
                        p: (x + GROUP_PAD + a, y + GROUP_TITLE + b)
                        for p, (a, b) in nested[id_].items()
                    }
                )
            else:
                flat[id_] = (x, y)
        wide = max((x + items[id_][0] for id_, (x, _) in spots.items()), default=0)
        tall = max((y + items[id_][1] for id_, (_, y) in spots.items()), default=0)
        return flat, wide, tall

    return {id_: Box(x, y, *sizes[id_]) for id_, (x, y) in inside(None)[0].items()}


def _layers(items, ties, flow, room):
    if not items:
        return {}
    across = flow == "right"
    main = {id_: size[0 if across else 1] for id_, size in items.items()}
    side = {id_: size[1 if across else 0] for id_, size in items.items()}
    rank, forward = _ranks(items, ties)
    rows, near = _rows(items, forward, rank)
    order = _untangle(rows, near)
    gap = (48 if across else 60) + room * 24
    spots = _line_up(order, near, side, gap)
    result, offset = {}, 0
    for level, row in enumerate(order):
        deep = max((main[n] for n in row if n in main), default=0)
        for n in row:
            if n in main:
                shift = _up((deep - main[n]) / 2 - UNIT + 1, UNIT)
                result[n] = (offset + shift, spots[n]) if across else (spots[n], offset + shift)
        crossing = [w for a, b, w in forward if rank[a] <= level < rank[b]]
        label = max(crossing, default=0) + 48 if across else 72
        offset += deep + _up(max(72, label) + 12 * min(len(crossing), 6) + room * 24, UNIT)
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
            row.sort(key=lambda n: _mean([seat[m] for m in near[n][0 if down else 1]], seat[n]))
        now = tangles(order)
        if now < fewest:
            fewest, best = now, [list(row) for row in order]
    return best


def _line_up(order, near, side, gap):
    size = {n: side.get(n, UNIT) for row in order for n in row}
    centre = {}
    for row in order:
        edge = 0
        for n in row:
            centre[n] = edge + size[n] / 2
            edge += size[n] + gap
    for turn in range(24):
        for row in order if turn % 2 else reversed(order):
            wish = [_mean([centre[m] for m in near[n][0] + near[n][1]], centre[n]) for n in row]
            low, high = wish[:], wish[:]
            for i in range(1, len(row)):
                low[i] = max(low[i], low[i - 1] + (size[row[i - 1]] + size[row[i]]) / 2 + gap)
            for i in reversed(range(len(row) - 1)):
                high[i] = min(high[i], high[i + 1] - (size[row[i]] + size[row[i + 1]]) / 2 - gap)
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


def _mean(values, otherwise):
    return sum(values) / len(values) if values else otherwise


def _keep(drawing, sizes):
    boxes, late = {}, []
    by_hand = {id_ for id_, place in drawing.places.items() if len(place) > 2}
    for id_ in sorted(drawing.places, key=lambda id_: id_ not in by_hand):
        x, y = (round(v / UNIT) * UNIT for v in drawing.places[id_][:2])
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
        else (_mean([b.middle[0] for b in around], 0), _mean([b.middle[1] for b in around], 0))
    )
    left, top = min(b.x for b in boxes.values()), min(b.y for b in boxes.values())
    right, bottom = max(b.right for b in boxes.values()), max(b.bottom for b in boxes.values())
    words = max(
        (
            width(link.name, LABEL_SIZE)
            for link in drawing.links.values()
            if id_ in (link.start, link.end)
        ),
        default=0,
    )
    aside = max(0, _up(words + 2 * GROUP_PAD, UNIT) - 48)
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
            if (best is None or cost < best[0]) and _borders_ok(drawing, id_, {**boxes, id_: box}):
                best = cost, box
    return best[1] if best else Box(right + 96, top, *size)


def _reach(box, point):
    return abs(box.middle[0] - point[0]) + abs(box.middle[1] - point[1])


def _borders_ok(drawing, id_, boxes):
    borders = group_boxes(drawing, boxes)
    above = {None: set()}
    for group in drawing.groups:
        up, seen = group, set()
        while up is not None:
            seen.add(up)
            up = drawing.groups[up].group
        above[group] = seen
    for group, border in borders.items():
        for other in boxes:
            if group not in above[drawing.parts[other].group] and border.hits(boxes[other]):
                return False
        for name, box in borders.items():
            if (
                name != group
                and group not in above[name]
                and name not in above[group]
                and border.hits(box)
            ):
                return False
    return True
