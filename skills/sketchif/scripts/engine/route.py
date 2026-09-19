# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Right-angle arrows on the same grid as the boxes.

Two arrows may cross, but they never share a piece of line, and no arrow goes through
a box. When there is no such way, `draw_lines` leaves the link out and the caller asks
for more room.
"""

import math
from heapq import heappop, heappush
from itertools import pairwise

from .place import GROUP_PAD, KIND_SIZE, LABEL_SIZE, UNIT
from .text import width

BEND, CROSS, ALONG_BORDER, TOO_CLOSE, OFF_CENTRE = 9, 7, 3, 2, 2
OUT = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}
STUB, WORDS_REACH, HURRY = 2, 8, 1.1


def draw_lines(drawing, boxes, borders, first=()):
    """Find a line for every link: {link key: [(x, y), ...]}. The last point is the arrow's tip.

    The links in `first` choose their way before the others, so they get the clearest one.
    """
    board = _Board(drawing, boxes, borders)
    links = sorted(
        drawing.links.values(),
        key=lambda link: (link.key not in first, _distance(boxes[link.start], boxes[link.end])),
    )
    draft = _route_all(board, links, {})
    final = _route_all(board, links, _spread(draft, links, boxes))
    chosen = final if len(final) >= len(draft) else draft
    return {key: [(x * UNIT, y * UNIT) for x, y in line] for key, line in chosen.items()}


class _Board:
    def __init__(self, drawing, boxes, borders):
        self.cells = {
            id_: (b.x // UNIT, b.y // UNIT, b.right // UNIT, b.bottom // UNIT)
            for id_, b in boxes.items()
        }
        self.walls = {
            (x, y)
            for left, top, right, bottom in self.cells.values()
            for x in range(left - 1, right + 2)
            for y in range(top - 1, bottom + 2)
        }
        self.room = {}
        for left, top, right, bottom in self.cells.values():
            for y in range(top, bottom + 1):
                _leave_room(self.room, left, right, y)
        self.rims = {"h": set(), "v": set()}
        for id_, border in borders.items():
            left, top, right, bottom = (
                v // UNIT for v in (border.x, border.y, border.right, border.bottom)
            )
            self.rims["h"] |= {(x, y) for x in range(left, right + 1) for y in (top, bottom)}
            self.rims["v"] |= {(x, y) for y in range(top, bottom + 1) for x in (left, right)}
            title = int((GROUP_PAD + width(drawing.groups[id_].name, KIND_SIZE)) // UNIT) + 1
            self.walls |= {
                (x, y) for x in range(left + 1, left + title + 1) for y in (top + 1, top + 2)
            }
        every = self.cells.values()
        self.limits = (
            min(c[0] for c in every) - 8,
            min(c[1] for c in every) - 8,
            max(c[2] for c in every) + 8,
            max(c[3] for c in every) + 8,
        )

    def ports(self, id_, wanted):
        """Every place where a line can touch the box: (port, way out, extra cost)."""
        left, top, right, bottom = self.cells[id_]
        sides = {
            "right": [(right, y) for y in range(top + 1, bottom)],
            "left": [(left, y) for y in range(top + 1, bottom)],
            "down": [(x, bottom) for x in range(left + 1, right)],
            "up": [(x, top) for x in range(left + 1, right)],
        }
        for side, spots in sides.items():
            middle = (len(spots) - 1) / 2
            best = wanted[1] if wanted and wanted[0] == side else middle
            away = 0 if not wanted or wanted[0] == side else BEND
            for index, spot in enumerate(spots):
                yield spot, OUT[side], away + abs(index - best) * OFF_CENTRE


class _Taken:
    """The cells that lines already use, and how much room is left around them."""

    def __init__(self, board):
        self.cells = {}
        self.beside = {"h": set(), "v": set()}
        self.room = dict(board.room)

    def add(self, line):
        corners = _corners(line)
        for (x1, y1), (x2, y2) in pairwise(corners):
            axis = "h" if y1 == y2 else "v"
            for x in range(min(x1, x2), max(x1, x2) + 1):
                for y in range(min(y1, y2), max(y1, y2) + 1):
                    self.cells[x, y] = "x" if (x, y) in self.cells else axis
                    self.beside[axis] |= (
                        {(x, y - 1), (x, y + 1)} if axis == "h" else {(x - 1, y), (x + 1, y)}
                    )
                    if axis == "v":
                        _leave_room(self.room, x, x, y)
        for corner in corners:
            self.cells[corner] = "x"


def _leave_room(room, left, right, y):
    for far in range(1, WORDS_REACH + 1):
        for x in (left - far, right + far):
            room[x, y] = min(far, room.get((x, y), far))


def _distance(a, b):
    return abs(a.middle[0] - b.middle[0]) + abs(a.middle[1] - b.middle[1])


def _route_all(board, links, wanted):
    order = list(links)
    best = {}
    for _ in range(4):
        used, lines, failed = _Taken(board), {}, []
        for link in order:
            line = _search(board, used, link, wanted)
            if line:
                lines[link.key] = _corners(line)
                used.add(line)
            else:
                failed.append(link)
        if len(lines) > len(best):
            best = lines
        if not failed:
            break
        order = failed + [link for link in order if link not in failed]
    return best


def _search(board, taken, link, wanted):
    used, beside, room = taken.cells, taken.beside, taken.room
    goals = {}
    for port, out, extra in board.ports(link.end, wanted.get((link.key, "end"))):
        gate = _gate(board, used, port, out)
        if gate and extra < goals.get((gate, (-out[0], -out[1])), (1e9,))[0]:
            goals[gate, (-out[0], -out[1])] = extra, port
    if not goals:
        return None
    arrivals = {}
    for (gate, inward), (extra, port) in goals.items():
        arrivals.setdefault(gate, []).append((inward, extra, port))
    left, top, right, bottom = board.cells[link.end]
    left, top, right, bottom = left - STUB, top - STUB, right + STUB, bottom + STUB

    def remaining(cell):
        return HURRY * (
            max(left - cell[0], 0, cell[0] - right) + max(top - cell[1], 0, cell[1] - bottom)
        )

    queue, cost, before = [], {}, {}
    for port, out, extra in board.ports(link.start, wanted.get((link.key, "start"))):
        gate = _gate(board, used, port, out)
        if gate and extra < cost.get((gate, out), 1e9):
            cost[gate, out], before[gate, out] = extra, port
            heappush(queue, (extra + remaining(gate), extra, gate, out))
    low_x, low_y, high_x, high_y = board.limits
    words = 1 + math.ceil((width(link.name, LABEL_SIZE) / 2 + 10) / UNIT) if link.name else 0
    best = None
    while queue:
        guess, so_far, cell, way = heappop(queue)
        if best and guess >= best[0]:
            break
        if so_far > cost[cell, way]:
            continue
        for inward, extra, port in arrivals.get(cell, ()):
            if inward[0] == -way[0] and inward[1] == -way[1]:
                continue
            turn = 0 if inward == way else BEND
            if (turn and cell in used) or (best and so_far + extra + turn >= best[0]):
                continue
            best = so_far + extra + turn, (cell, way), port
        for step in OUT.values():
            if step[0] == -way[0] and step[1] == -way[1]:
                continue
            turning = step != way
            if turning and cell in used:
                continue
            ahead = cell[0] + step[0], cell[1] + step[1]
            if (
                not (low_x <= ahead[0] <= high_x and low_y <= ahead[1] <= high_y)
                or ahead in board.walls
            ):
                continue
            axis = "h" if step[0] else "v"
            other = used.get(ahead)
            if other and (other == "x" or other == axis):
                continue
            price = (
                so_far
                + 1
                + BEND * turning
                + CROSS * bool(other)
                + ALONG_BORDER * (ahead in board.rims[axis])
            )
            price += TOO_CLOSE * (ahead in beside[axis]) + (
                axis == "v" and room.get(ahead, words) < words
            )
            if price < cost.get((ahead, step), 1e9):
                cost[ahead, step], before[ahead, step] = price, (cell, way)
                heappush(queue, (price + remaining(ahead), price, ahead, step))
    if not best:
        return None
    line, state = [best[2]], best[1]
    while state in cost:
        line.append(state[0])
        state = before[state]
    return [state, *reversed(line)]


def _gate(board, used, port, out):
    first = port[0] + out[0], port[1] + out[1]
    gate = port[0] + STUB * out[0], port[1] + STUB * out[1]
    if port in used or first in used or gate in board.walls or gate in used:
        return None
    return gate


def _corners(line):
    kept = [line[0]]
    for before, here, after in zip(line, line[1:], line[2:], strict=False):
        if here == before:
            continue
        if (before[0] == here[0]) != (here[0] == after[0]) or (before[1] == here[1]) != (
            here[1] == after[1]
        ):
            kept.append(here)
    return [*kept, line[-1]]


def _spread(lines, links, boxes):
    sides = {}
    for link in links:
        if link.key not in lines:
            continue
        line = lines[link.key]
        for end, id_, port, next_, other in (
            ("start", link.start, line[0], line[1], link.end),
            ("end", link.end, line[-1], line[-2], link.start),
        ):
            step = (
                (next_[0] > port[0]) - (next_[0] < port[0]),
                (next_[1] > port[1]) - (next_[1] < port[1]),
            )
            side = next(name for name, way in OUT.items() if way == step)
            along = 1 if side in ("left", "right") else 0
            sides.setdefault((id_, side), []).append((boxes[other].middle[along], link.key, end))
    wanted = {}
    for (id_, side), ends in sides.items():
        box = boxes[id_]
        spots = (box.h if side in ("left", "right") else box.w) // UNIT - 1
        roomy = 2 if side in ("left", "right") else 5
        apart = min(roomy, (spots - 1) / (len(ends) - 1)) if len(ends) > 1 else 0
        for index, (_, key, end) in enumerate(sorted(ends)):
            wanted[key, end] = side, round((spots - 1) / 2 + (index - (len(ends) - 1) / 2) * apart)
    return wanted
