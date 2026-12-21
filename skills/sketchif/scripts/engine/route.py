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

from .causes import sign_box
from .place import GROUP_PAD, UNIT, label_width, title_width
from .runs import fates, numbers

# Every price is ten times bigger than it reads, so all of them are whole numbers.
STEP, BEND, CROSS, ALONG_BORDER, TOO_CLOSE, OFF_CENTRE = 10, 90, 70, 30, 20, 20
HURRY = 11
STUB, WORDS_REACH, AROUND = 2, 8, 9
WAYS = {"right": 0, "left": 1, "down": 2, "up": 3}
FAR = 1 << 40


def draw_lines(drawing, boxes, borders, first=(), draft=False, fixed=None):
    """Find a line for every link: {link key: [(x, y), ...]}. The last point is the arrow's tip.

    The links in `first` choose their way before the others, so they get the clearest one. The lines
    in `fixed` are there already, as in a tree, and the others go around them.
    """
    tree, fixed = fixed is not None, fixed or {}
    if len(fixed) == len(drawing.links):
        return fixed
    board = _Board(drawing, boxes, borders)
    board.there = [[board.cell(x // UNIT, y // UNIT) for x, y in li] for li in fixed.values()]
    if tree:
        board.feet = {id_: [] for id_ in board.signs}
        for key, line in zip(fixed, board.there, strict=True):
            board.feet.get(drawing.links[key].end, []).append(line)
    links = sorted(
        (link for link in drawing.links.values() if link.key not in fixed),
        key=lambda link: (link.key not in first, _distance(boxes[link.start], boxes[link.end])),
    )
    chosen = _route_all(board, links, {})
    if not draft:
        final = _route_all(board, links, _spread(chosen, links, boxes))
        chosen = final if len(final) >= len(chosen) else chosen
    found = {key: [(x * UNIT, y * UNIT) for x, y in line] for key, line in chosen.items()}
    return {**fixed, **found}


class _Board:
    """The grid as flat lists. A cell is one number, and a rim of walls keeps lines inside.

    `price[0]` is what a flat step into a cell costs and `price[1]` an upright one.
    0 means that nothing can go there.
    """

    def __init__(self, drawing, boxes, borders):
        self.sides = {
            id_: (b.x // UNIT, b.y // UNIT, b.right // UNIT, b.bottom // UNIT)
            for id_, b in boxes.items()
        }
        steps, self.words = numbers(drawing), {}
        self.marked = fates(drawing).keys()
        for key, link in drawing.links.items():
            wide = label_width(link.words, len(steps.get(key, ())))
            self.words[key] = 1 + math.ceil((wide / 2 + 3) / UNIT) if wide else 0
        every = self.sides.values()
        edges = [box.grow(AROUND * UNIT) for box in boxes.values()]
        edges += [box.grow(4 * UNIT) for box in borders.values()]
        self.left = min(b.x for b in edges) // UNIT
        self.top = min(b.y for b in edges) // UNIT
        self.wide = max(b.right for b in edges) // UNIT + 1 - self.left
        self.high = max(b.bottom for b in edges) // UNIT + 1 - self.top
        self.moves = (1, -1, self.wide, -self.wide)
        size = self.wide * self.high
        self.price = [STEP] * size, [STEP] * size
        self.room = [WORDS_REACH + 1] * size
        self.there = []
        self.feet = {}  # in a tree: the lines into a box with a sign, which come together there
        self._walls(range(self.wide), (0, self.high - 1), exact=True)
        self._walls((0, self.wide - 1), range(self.high), exact=True)
        for left, top, right, bottom in every:
            self._walls(range(left - 1, right + 2), range(top - 1, bottom + 2))
            for y in range(top, bottom + 1):
                self.leave_room(self.room, left, right, y)
        self.signs = {
            id_: sign for id_, b in boxes.items() if (sign := sign_box(drawing.parts[id_], b))
        }
        for sign in self.signs.values():
            left, low = sign.x // UNIT, math.ceil(sign.bottom / UNIT)
            self._walls(range(left, left + sign.w // UNIT + 1), range(sign.y // UNIT, low + 1))
        for id_, border in borders.items():
            self._border(border, title_width(drawing.groups[id_].name))

    def cell(self, x, y):
        return (y - self.top) * self.wide + x - self.left

    def point(self, cell):
        return cell % self.wide + self.left, cell // self.wide + self.top

    def leave_room(self, room, left, right, y):
        """Remember how far the next thing is, so that words fit beside an upright line."""
        for far in range(1, WORDS_REACH + 1):
            for x in (left - far, right + far):
                if 0 <= x - self.left < self.wide:
                    cell = self.cell(x, y)
                    room[cell] = min(far, room[cell])

    def ports(self, id_, wanted):
        """Every place where a line can touch the box: (port, way out, extra price)."""
        left, top, right, bottom = self.sides[id_]
        sides = {
            "right": [(right, y) for y in range(top + 1, bottom)],
            "left": [(left, y) for y in range(top + 1, bottom)],
            "down": [(x, bottom) for x in range(left + 1, right)],
            "up": [(x, top) for x in range(left + 1, right)],
        }
        if id_ in self.marked:
            # The mark of the main run sits on the upper right corner.
            sides["right"], sides["up"] = sides["right"][1:], sides["up"][:-1]
        if id_ in self.signs:
            # Its sign hangs in the middle of the lower side.
            middle = (left + right) / 2
            sides["down"] = [spot for spot in sides["down"] if abs(spot[0] - middle) > 2]
        for side, spots in sides.items():
            middle = (len(spots) - 1) / 2
            best = wanted[1] if wanted and wanted[0] == side else middle
            away = 0 if not wanted or wanted[0] == side else BEND
            for index, spot in enumerate(spots):
                yield self.cell(*spot), WAYS[side], away + int(abs(index - best) * OFF_CENTRE)

    def _walls(self, xs, ys, exact=False):
        for x in xs:
            for y in ys:
                cell = y * self.wide + x if exact else self.cell(x, y)
                self.price[0][cell] = self.price[1][cell] = 0

    def _border(self, border, title):
        left, top, right, bottom = (
            v // UNIT for v in (border.x, border.y, border.right, border.bottom)
        )
        flat, upright = self.price
        for x in range(left, right + 1):
            for cell in (self.cell(x, top), self.cell(x, bottom)):
                flat[cell] += ALONG_BORDER if flat[cell] else 0
        for y in range(top, bottom + 1):
            for cell in (self.cell(left, y), self.cell(right, y)):
                upright[cell] += ALONG_BORDER if upright[cell] else 0
        end = left + int((GROUP_PAD + title) // UNIT) + 2
        self._walls(range(left + 1, end + 1), (top + 1, top + 2))


class _Taken:
    """What the lines that are already there change: prices, room, and cells without a turn."""

    def __init__(self, board):
        self.board = board
        self.price = board.price[0][:], board.price[1][:]
        self.room = board.room[:]
        self.used = bytearray(len(self.room))
        self.beside = bytearray(len(self.room)), bytearray(len(self.room))
        self.feet = {id_: lines[:] for id_, lines in board.feet.items()}
        for line in dict.fromkeys(pair for one in board.there for pair in pairwise(one)):
            self.add(line)

    def add(self, line):
        """Take the cells of one line. `line` has the cells where it starts, turns and ends."""
        board = self.board
        for one, two in pairwise(line):
            low, high = min(one, two), max(one, two)
            upright = (high - low) % board.wide == 0 and high - low >= board.wide
            step, aside = (board.wide, 1) if upright else (1, board.wide)
            along, across = self.price[upright], self.price[not upright]
            for cell in range(low, high + 1, step):
                along[cell] = 0
                if self.used[cell]:
                    across[cell] = 0
                elif across[cell]:
                    across[cell] += CROSS
                self.used[cell] = 1
                for near in (cell - aside, cell + aside):
                    if not self.beside[upright][near]:
                        self.beside[upright][near] = 1
                        along[near] += TOO_CLOSE if along[near] else 0
                if upright:
                    x, y = board.point(cell)
                    board.leave_room(self.room, x, x, y)
        for corner in line:
            self.price[0][corner] = self.price[1][corner] = 0


def _distance(a, b):
    return abs(a.middle[0] - b.middle[0]) + abs(a.middle[1] - b.middle[1])


def _route_all(board, links, wanted):
    order = list(links)
    best = {}
    for _ in range(4):
        taken, lines, failed = _Taken(board), {}, []
        for link in order:
            line = _search(board, taken, link, wanted)
            if line:
                lines[link.key] = [board.point(cell) for cell in line]
                taken.add(line)
                taken.feet.get(link.end, []).append(line)
            else:
                failed.append(link)
        if len(lines) > len(best):
            best = lines
        if not failed:
            break
        order = failed + [link for link in order if link not in failed]
    return best


def _search(board, taken, link, wanted):
    """The cheapest way for one link, as the cells where it starts, turns and ends."""
    wide, moves, price, used, room = board.wide, board.moves, taken.price, taken.used, taken.room
    arrivals, tails = {}, {}
    if link.end in taken.feet:
        for gate, inward, extra, tail in _joins(board, taken, link.end):
            arrivals.setdefault(gate, []).append((inward, extra, tail[0]))
            tails[tail[0]] = tail[1:]
    else:
        for port, out, extra in board.ports(link.end, wanted.get((link.key, "end"))):
            gate = _gate(board, taken, port, out)
            if gate:
                arrivals.setdefault(gate, []).append((out ^ 1, extra, port))
    if not arrivals:
        return None
    ahead_x, ahead_y = _guesses(board, link.end)
    cost, before = [FAR] * (4 * len(used)), {}
    queue = []
    for port, out, extra in board.ports(link.start, wanted.get((link.key, "start"))):
        gate = _gate(board, taken, port, out)
        if gate and extra < cost[4 * gate + out]:
            state = 4 * gate + out
            cost[state], before[state] = extra, -port
            heappush(queue, (extra + ahead_x[gate % wide] + ahead_y[gate // wide], state))
    words = board.words.get(link.key, 0)
    done, best, end = bytearray(len(cost)), FAR, None
    while queue:
        guess, state = heappop(queue)
        if guess >= best:
            break
        if done[state]:
            continue
        done[state] = 1
        so_far, cell, way = cost[state], state >> 2, state & 3
        for inward, extra, port in arrivals.get(cell, ()):
            if inward == way or (inward != way ^ 1 and not used[cell]):
                whole = so_far + extra + (0 if inward == way else BEND)
                if whole < best:
                    best, end = whole, (state, port, inward)
        for step in (way,) if used[cell] else (way, way ^ 2, way ^ 3):
            ahead = cell + moves[step]
            toll = price[step >> 1][ahead]
            if not toll:
                continue
            now = so_far + toll + (0 if step == way else BEND)
            if step > 1 and room[ahead] < words:
                now += STEP
            state_ahead = 4 * ahead + step
            if now < cost[state_ahead]:
                cost[state_ahead], before[state_ahead] = now, state
                heappush(queue, (now + ahead_x[ahead % wide] + ahead_y[ahead // wide], state_ahead))
    return [*_trace(before, *end), *tails.get(end[1], [])] if end else None


def _joins(board, taken, id_):
    """Where a line can come to the sign under a box: at its foot, or into a line that goes there
    already. An arrow into the box itself would say that this cause alone is enough."""
    left, _, right, bottom = board.sides[id_]
    lines, middle = taken.feet[id_], (left + right) // 2
    if not lines:
        gate = board.cell(middle, math.ceil(board.signs[id_].bottom / UNIT) + STUB)
        if board.price[1][gate] and not taken.used[gate]:
            yield gate, WAYS["up"], 0, [board.cell(middle, bottom)]
        return
    foot = math.ceil(board.signs[id_].bottom / UNIT)
    for line in lines:
        for index, (one, two) in enumerate(pairwise(line)):
            flat = board.point(one)[1] == board.point(two)[1]
            step = 1 if flat else board.wide
            for cell in range(min(one, two), max(one, two) + step, step):
                if board.point(cell)[1] <= foot:
                    continue
                for out in WAYS.values():
                    if gate := _gate(board, taken, cell, out, join=True):
                        rest = line[index + 1 :] if cell != two else line[index + 2 :]
                        yield (
                            gate,
                            out ^ 1,
                            0 if flat or cell in (one, two) else BEND,
                            [cell, *rest],
                        )


def _guesses(board, id_):
    left, top, right, bottom = board.sides[id_]
    left, top = left - STUB - board.left, top - STUB - board.top
    right, bottom = right + STUB - board.left, bottom + STUB - board.top
    return (
        [HURRY * max(left - x, 0, x - right) for x in range(board.wide)],
        [HURRY * max(top - y, 0, y - bottom) for y in range(board.high)],
    )


def _trace(before, state, port, inward):
    line, way = [port], inward
    while state >= 0:
        if state & 3 != way:
            line.append(state >> 2)
            way = state & 3
        state = before[state]
    return [-state, *reversed(line)]


def _gate(board, taken, port, out, join=False):
    step = board.moves[out]
    gate = port + STUB * step
    if taken.used[port] and not join:
        return None
    if taken.used[port + step] or taken.used[gate] or not board.price[0][gate]:
        return None
    return gate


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
            if next_[1] == port[1]:
                side = "right" if next_[0] > port[0] else "left"
            else:
                side = "down" if next_[1] > port[1] else "up"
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
