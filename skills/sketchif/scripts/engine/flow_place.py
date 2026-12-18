# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Where the symbols of a process stand, and the way of every arrow.

Time goes from left to right in columns, and each lane has one row or more. The main way takes the
first row of its lane, so it stays straight. An arrow goes in the gaps between columns and rows, or
through a free place, and never through a symbol. The gaps grow only where lines need them.
"""

import math
from dataclasses import dataclass, field
from heapq import heappop, heappush
from itertools import pairwise, permutations

from .flow import ALL, ASK, END, START, STEP, flow_of
from .lanes import lanes_for
from .place import Box
from .text import width, wrap
from .words import speaking

TASK_TEXT, TASK_LINE, WHO, WHO_LINE = 13, 17, 11.5, 16
SIGN_ROOM, TASK_PAD, TASK_LINES = 36, 11, 4
TASK_WIDTHS = (156, 168, 180, 192, 204, 216, 240)
DIAMOND, ROUND = 25, 16
WORD, WORD_LINE, WORD_ROOM, ASK_ROOM = 12.5, 15.5, 96, 128
STORE_W, STORE_H, STORE_GAP = 38, 30, 20
HEAD_TEXT, HEAD_LINE, HEAD_ROOM = 14, 19, 124
GAP, LANE_PAD, NEAR, TRACK = 46, 22, 23, 14
POOL_GAP = 26
ASIDE, SIDE = {ALL: 14, ASK: 22}, 14  # how far the ways beside a corner are apart
BEND, CROSS, OFF, BESIDE, BACKWARDS = 60, 50, 3, 25, 1.5
RIGHT, LEFT, DOWN, UP = 0, 1, 2, 3
MOVES = ((1, 0), (-1, 0), (0, 1), (0, -1))
SEARCHED = 7  # with more lanes, trying every order takes too long


@dataclass
class Words:
    """Some lines of text in the drawing. `box` is the room that they take."""

    lines: list[str]
    box: Box
    anchor: str = "start"


@dataclass
class Spot:
    """A symbol in its place. `box` is the symbol itself, and `reach` is how far everything that
    belongs to it goes from its middle: left, right, up and down."""

    box: Box
    reach: list
    lines: list[str] = field(default_factory=list)
    who: str = ""
    store: Box | None = None
    column: int = 0
    row: int = 0
    beside: tuple = (0,)  # how far from the middle an arrow may come in on the left
    above: tuple = (0,)  # and the same from above and from below

    @property
    def middle(self):
        return self.box.x + self.box.w / 2, self.box.y + self.box.h / 2


@dataclass
class Lane:
    """One role. `pool` is the number of its frame, because somebody else has another one."""

    name: str
    pool: int
    rows: int = 1
    y: float = 0
    h: float = 0


@dataclass
class FlowSheet:
    """The finished process. `lines` has a way for each arrow, or nothing when none was found."""

    flow: object
    what: str
    lanes: list[Lane]
    spots: dict[str, Spot]
    lines: dict[int, list]
    words: dict[tuple, Words]
    head: float
    wide: float
    high: float
    lane_of: dict[str, int]
    pools: list[Box] = field(default_factory=list)


def sheet_of(process, drawing):
    """The finished places of a process. The check and the picture both ask for them."""
    if process.sheet is None:
        with speaking(drawing.language):
            process.sheet = place_flow(flow_of(process, drawing), drawing)
    return process.sheet


def place_flow(flow, drawing):
    """Place everything, and find the ways."""
    what, homes, lanes = _lanes(flow, drawing)
    lane_of = {id_: homes[node.part] for id_, node in flow.nodes.items()}
    back, column = _columns(flow)
    row = _rows(flow, lanes, lane_of, column, back)
    exits = _exits(flow, row, lanes, lane_of, back)
    spots = _spots(flow, drawing, lanes, lane_of, exits)
    for id_, spot in spots.items():
        spot.column = column[id_]
        spot.row = sum(lane.rows for lane in lanes[: lane_of[id_]]) + row[id_]
    board = _Board(flow, spots, lanes, exits, back)
    head = max(min(HEAD_ROOM, width(lane.name, HEAD_TEXT)) for lane in lanes) + 2 * SIDE
    sheet = board.finish(max(84, round(head)))
    sheet.what, sheet.lane_of = what, lane_of
    _name_ways(sheet, exits)
    return sheet


def _lanes(flow, drawing):
    """What makes a lane, the lane of each part, and the lanes from top to bottom. A part that
    somebody else controls has a pool of its own. Ours are one pool."""
    doers = dict.fromkeys(node.part for node in flow.nodes.values())
    ours = [id_ for id_ in doers if not drawing.parts[id_].outside]
    what, mine = lanes_for(drawing, ours) if ours else ("part", {})
    names = {id_: (True, mine[id_]) if id_ in mine else (False, id_) for id_ in doers}
    order = list(dict.fromkeys(names.values()))
    first = order.index(next((one for one in order if one[0]), order[0]))
    hops = {}
    for arrow in flow.arrows:
        pair = [names[flow.nodes[id_].part] for id_ in (arrow.start, arrow.end)]
        if pair[0] != pair[1]:
            hops[tuple(pair)] = hops.get(tuple(pair), 0) + (3 if arrow.main else 2)
    top, own = order[:first], [one for one in order if one[0]]
    low = [one for one in order if not one[0] and one not in top]
    order = _calmest(top, own, low, hops)
    lanes = [
        Lane(name if ours_ else drawing.parts[name].name, len(top) if ours_ else n)
        for n, (ours_, name) in enumerate(order)
    ]
    for n, (ours_, _) in enumerate(order):
        lanes[n].pool = len(top) if ours_ else n if n < len(top) else n - len(own) + 1
    return what, {id_: order.index(name) for id_, name in names.items()}, lanes


def _calmest(top, own, low, hops):
    """The order of our lanes with the shortest ways between them. The one that begins stays first,
    and without a clear reason the order is the one of the first steps."""
    if not 2 < len(own) <= SEARCHED:
        return [*top, *own, *low]

    def cost(order):
        at = {one: n for n, one in enumerate([*top, *order, *low])}
        far = sum(times * (abs(at[a] - at[b]) - 1) for (a, b), times in hops.items())
        return far + 0.01 * sum(abs(n - own.index(one)) for n, one in enumerate(order))

    best = min(([own[0], *rest] for rest in permutations(own[1:])), key=cost)
    return [*top, *best, *low]


def _columns(flow):
    """The arrows that go back in time, and the column of each symbol: one after the last symbol
    that leads to it."""
    after = {id_: [] for id_ in flow.nodes}
    for arrow in sorted(flow.arrows, key=lambda a: not a.main):
        after[arrow.start].append(arrow.end)
    back, done, order, way = set(), set(), [], []

    def visit(id_):
        way.append(id_)
        for goal in after[id_]:
            if goal in way:
                back.add((id_, goal))
            elif goal not in done:
                visit(goal)
        way.pop()
        done.add(id_)
        order.append(id_)

    for id_, node in flow.nodes.items():
        if node.kind == START:
            visit(id_)
    column = dict.fromkeys(flow.nodes, 0)
    for id_ in reversed(order):
        for goal in after[id_]:
            if (id_, goal) not in back:
                column[goal] = max(column[goal], column[id_] + 1)
    return back, column


def _rows(flow, lanes, lane_of, column, back):
    """The row of each symbol in its lane. The main way comes first and stays in the middle. A way
    that goes on to a lane above takes the row above it, and an arrow keeps the places free that it
    goes through."""
    taken, row, before, after = set(), {}, {}, {}
    for arrow in flow.arrows:
        if (arrow.start, arrow.end) not in back:
            before.setdefault(arrow.end, []).append(arrow.start)
        after.setdefault(arrow.start, []).append(arrow.end)
    side = {id_: _side(id_, after, lane_of) for id_ in flow.nodes}
    order = sorted(
        flow.nodes.values(), key=lambda n: (not n.main, column[n.id], not side[n.id], n.id)
    )
    for node in order:
        lane, here = lane_of[node.id], column[node.id]
        known = sorted((i for i in before.get(node.id, ()) if i in row), key=lambda i: -column[i])
        same = [row[id_] for id_ in known if lane_of[id_] == lane]
        tries = [*same, 0]
        for far in range(1, len(flow.nodes) + 1):
            tries += [-far, far] if side[node.id] < 0 else [far, -far]
        for mine in tries:
            first = here
            if known:
                turns = flow.nodes[known[0]].kind in (ASK, ALL)
                straight = lane_of[known[0]] == lane and row[known[0]] == mine
                # From a diamond the arrow goes straight down or up before it goes on.
                first = min(here, column[known[0]] + (0 if turns and not straight else 1))
            room = {(lane, col, mine) for col in range(first, here + 1)}
            if not room & taken:
                break
        row[node.id] = mine
        taken |= room
    for n, lane in enumerate(lanes):
        mine = [row[id_] for id_ in row if lane_of[id_] == n]
        lane.rows = max(mine) - min(mine) + 1
        row |= {id_: row[id_] - min(mine) for id_ in row if lane_of[id_] == n}
    return row


def _side(id_, after, lane_of):
    """-1 when the way from here goes on to a lane above, 1 for one below, and 0 when it stays."""
    here, seen = lane_of[id_], set()
    while id_ not in seen and id_ in after:
        seen.add(id_)
        id_ = after[id_][0]
        if lane_of[id_] != here:
            return -1 if lane_of[id_] < here else 1
    return 0


def _exits(flow, row, lanes, lane_of, back):
    """The corner where each arrow leaves a symbol: {place in `arrows`: (side, how far aside)}. Only
    a diamond has a choice. The way that goes straight on takes the right corner, the ones that go
    furthest up and down take those corners, and the others stand beside the right one."""
    found = {}
    level = {id_: sum(lane.rows for lane in lanes[: lane_of[id_]]) + row[id_] for id_ in flow.nodes}
    for id_, node in flow.nodes.items():
        ways = [n for n, arrow in enumerate(flow.arrows) if arrow.start == id_]
        if node.kind not in (ASK, ALL) or len(ways) < 2:
            found |= {n: (RIGHT, 0) for n in ways}
            continue
        far = {}
        for n in ways:
            goal = flow.arrows[n].end
            far[n] = level[goal] - level[id_] or (-0.5 if (id_, goal) in back else 0)
        ways.sort(key=lambda n: (far[n], flow.arrows[n].main))
        straight = any(not far[n] for n in ways)
        for n, side in ((ways[0], UP), (ways[-1], DOWN)):
            right = far[n] * (1 if side == DOWN else -1) <= 0
            if not right and (straight or len(ways) - len(found.keys() & ways) > 1):
                found[n] = side, 0
        rest = [n for n in ways if n not in found]
        middle = next((k for k, n in enumerate(rest) if not far[n]), None)
        if middle is None:
            middle = next((k for k, n in enumerate(rest) if flow.arrows[n].main), 0)
        found |= {n: (RIGHT, (k - middle) * ASIDE[node.kind]) for k, n in enumerate(rest)}
    return found


def _spots(flow, drawing, lanes, lane_of, exits):
    """Every symbol with its words, still without a place."""
    spots = {}
    steps = [node for node in flow.nodes.values() if node.kind == STEP]
    size = _task_size(steps, drawing, lanes, lane_of)
    for id_, node in flow.nodes.items():
        used = {exits[n]: a for n, a in enumerate(flow.arrows) if a.start == id_}
        coming = sum(arrow.end == id_ for arrow in flow.arrows)
        if node.kind == STEP:
            spots[id_] = _task(node, drawing, lanes[lane_of[id_]].name, *size)
            if coming > 1:
                spots[id_].beside, spots[id_].above = (-16, 0, 16), (-28, 0, 28)
        elif node.kind in (ASK, ALL):
            spots[id_] = _diamond(node, used, coming)
        else:
            spots[id_] = Spot(Box(0, 0, 2 * ROUND, 2 * ROUND), [ROUND] * 4)
    names = _ends(flow, drawing)
    for id_, words in names.items():
        side = max(width(line, WORD) for line in words) / 2
        reach = spots[id_].reach
        reach[0], reach[1] = max(reach[0], side), max(reach[1], side)
        reach[3] += WORD_LINE * len(words) + 6
        spots[id_].lines = words
    return spots


def _ends(flow, drawing):
    """The words below the ends, and below the starts, when there are several: which run it is."""
    found = {}
    for kind in (START, END):
        same = [id_ for id_, node in flow.nodes.items() if node.kind == kind]
        for arrow in flow.arrows if len(same) > 1 else ():
            id_ = arrow.start if kind == START else arrow.end
            if id_ in same:
                found[id_] = wrap(drawing.runs[arrow.runs[0]].name, WORD, WORD_ROOM)
    return found


def _task_words(node, drawing, lane, wide):
    """The words of a step, and who does it when the lane doesn't say it."""
    room = wide - SIGN_ROOM - TASK_PAD
    who = drawing.parts[node.part].name
    lines = wrap(node.say.rstrip(".。"), TASK_TEXT, room)
    return lines, wrap(who, WHO, room) if who != lane else []


def _task_size(steps, drawing, lanes, lane_of):
    """One size for all steps, because equal boxes are calm. They get wider before they get high."""
    for wide in TASK_WIDTHS:
        words = [_task_words(node, drawing, lanes[lane_of[node.id]].name, wide) for node in steps]
        if all(len(lines) <= TASK_LINES and len(who) < 2 for lines, who in words):
            break
    high = [
        len(lines) * TASK_LINE + len(who) * WHO_LINE + (12 if node.inside else 0)
        for node, (lines, who) in zip(steps, words, strict=True)
    ]
    return wide, 2 * math.ceil(max(64, 2 * TASK_PAD + max(high) + 2) / 2)


def _task(node, drawing, lane, wide, high):
    lines, who = _task_words(node, drawing, lane, wide)
    spot = Spot(Box(0, 0, wide, high), [wide / 2, wide / 2, high / 2, high / 2], lines, who)
    if node.store:
        spot.store = Box(SIGN_ROOM, high + STORE_GAP, STORE_W, STORE_H)
        spot.reach[3] += STORE_GAP + STORE_H + 4
    return spot


def _diamond(node, used, coming):
    """A diamond is as big as its ways need. Its question stands where no way goes."""
    aside = [abs(port[1]) for port in used]
    free = 2 - ((UP, 0) in used) - ((DOWN, 0) in used)
    free -= bool(node.say and free)
    more = max(0, coming - free) // 2  # beside the left corner, when no other one is free
    beside = tuple(k * ASIDE[ALL] for k in range(-more, more + 1))
    aside.append(beside[-1])
    half = max(DIAMOND, max(aside) + ASIDE[node.kind])
    reach = [half] * 4
    lines = wrap(node.say, WORD, ASK_ROOM) if node.say else []
    top = _over(half, used)
    if lines:
        wide, high = max(width(line, WORD) for line in lines), WORD_LINE * len(lines)
        if (UP, 0) not in used or (DOWN, 0) not in used:
            side = 2 if (UP, 0) not in used else 3
            reach[side] = (top if side == 2 else half + 7) + high + 1
            reach[0], reach[1] = max(half, wide / 2), max(half, wide / 2)
        else:
            reach[2] = half - 4 + high + 1
            reach[0] = max(half, wide + 10)
    for (side, away), arrow in used.items():
        if not arrow.name:
            continue
        words = way_words(arrow.name, any(port[1] for port in used))
        wide, high = max(width(line, WORD) for line in words), WORD_LINE * len(words)
        reach[1] = max(reach[1], (half if side == RIGHT else 0) + wide + 14)
        if side == DOWN:
            reach[3] = max(reach[3], half + high + 8)
        elif side == UP:
            reach[2] = max(reach[2], top + high + 3)
        elif not away:
            reach[2] = max(reach[2], high + 10)
    return Spot(Box(0, 0, 2 * half, 2 * half), reach, lines, beside=beside)


def _over(half, used):
    """How far above the middle of a diamond words can begin, so that they stay clear of the name
    of the way that goes straight on. `used` has the arrow at each corner."""
    name = used[RIGHT, 0].name if (RIGHT, 0) in used else ""
    tight = any(port[1] for port in used)
    return max(half + 6, WORD_LINE * len(way_words(name, tight)) + 7 if name else 0)


def way_words(name, tight):
    """The name of a way in lines. Ways that are close together have one line each."""
    return [name] if tight else wrap(name, WORD, WORD_ROOM)


class _Board:
    """The gaps and the middles of columns and rows as lines, and the ways that arrows take on them.

    `xs` and `ys` are lists of (kind, column or row, number): "in" goes through symbols and "gap"
    between them. `flat` and `upright` say which points a line already uses, so that no two arrows
    share a piece or a corner. They may only cross.
    """

    def __init__(self, flow, spots, lanes, exits, back):
        self.flow, self.spots, self.lanes = flow, spots, lanes
        self.exits, self.back = exits, back
        self.taken = {(flow.arrows[n].start, *port) for n, port in exits.items()}
        self.cells = {(spot.column, spot.row): id_ for id_, spot in spots.items()}
        self.columns = 1 + max(spot.column for spot in spots.values())
        self.starts = [sum(lane.rows for lane in lanes[:n]) for n in range(len(lanes))]
        self.rows = sum(lane.rows for lane in lanes)
        self.left, self.right = self._reach(0, 1, "column", self.columns)
        self.up, self.down = self._reach(2, 3, "row", self.rows)

    def _reach(self, low, high, name, count):
        out = [0] * count, [0] * count
        for spot in self.spots.values():
            n = getattr(spot, name)
            out[0][n] = max(out[0][n], spot.reach[low])
            out[1][n] = max(out[1][n], spot.reach[high])
        # An empty row still has the height of a line of text, and every place is a whole number.
        return [[math.ceil(max(one, 16)) for one in side] for side in out]

    def finish(self, head):
        """Route with more and more lines in the gaps, until every arrow has a way."""
        for tracks in (3, 5, 9):
            self._lines(tracks)
            ways = self._route_all()
            if len(ways) == len(self.flow.arrows):
                break
        return self._sheet(ways, head)

    # ---------- the lines ----------

    def _lines(self, tracks):
        wide, high = {}, {}
        for spot in self.spots.values():
            wide.setdefault(spot.column, {0}).update(spot.above)
            high.setdefault(spot.row, {0}).update(spot.beside)
        for n, (_, away) in self.exits.items():
            high[self.spots[self.flow.arrows[n].start].row].add(away)
        self.xs, self.ys = [("gap", -1, k) for k in range(tracks)], []
        for column in range(self.columns):
            self.xs += [("in", column, k) for k in sorted(wide.get(column, {0}))]
            self.xs += [("gap", column, k) for k in range(tracks)]
        for n, lane in enumerate(self.lanes):
            self.ys += [("top", n, k) for k in range(tracks)]
            for row in range(self.starts[n], self.starts[n] + lane.rows):
                self.ys += [("in", row, k) for k in sorted(high.get(row, {0}))]
                self.ys += [("gap", row, k) for k in range(tracks)]
        self.middle = tracks // 2
        px, py, _ = self._measure(
            {line for line in self.xs if line[0] == "gap"},
            {line for line in self.ys if line[0] != "in"},
            0,
        )
        self.px, self.py = [px[line] for line in self.xs], [py[line] for line in self.ys]
        # Whose place each point is, so that a search asks for it quickly.
        self.owner = [
            self.cells.get((a[1], b[1])) if a[0] == b[0] == "in" else None
            for b in self.ys
            for a in self.xs
        ]

    def _measure(self, across, down, head):
        """Where each line is, when only the lines in `across` and `down` are there."""
        px, x = {}, head
        for column in range(-1, self.columns):
            mine = sorted(line for line in across if line[1] == column)
            if column >= 0:
                x += self.left[column]
                px |= {line: x + line[2] for line in self.xs if line[:2] == ("in", column)}
                x += self.right[column]
            edge = column in (-1, self.columns - 1)
            wide = 2 * NEAR + TRACK * (len(mine) - 1) if mine else LANE_PAD if edge else GAP
            wide = max(wide, LANE_PAD if edge else GAP)
            start = x + (wide - TRACK * (len(mine) - 1)) / 2
            px |= {line: start + TRACK * n for n, line in enumerate(mine)}
            x += wide
        py, y, lanes = {}, 0, []
        for n, lane in enumerate(self.lanes):
            y += POOL_GAP if n and lane.pool != self.lanes[n - 1].pool else 0
            top = y
            mine = sorted(line for line in down if line[:2] == ("top", n))
            py |= {line: y + SIDE + TRACK * k for k, line in enumerate(mine)}
            y += max(LANE_PAD, SIDE + TRACK * (len(mine) - 1) + NEAR if mine else 0)
            for row in range(self.starts[n], self.starts[n] + lane.rows):
                y += self.up[row]
                py |= {line: y + line[2] for line in self.ys if line[:2] == ("in", row)}
                y += self.down[row]
                mine = sorted(line for line in down if line[:2] == ("gap", row))
                py |= {line: y + NEAR + TRACK * k for k, line in enumerate(mine)}
                last = row == self.starts[n] + lane.rows - 1
                room = NEAR + TRACK * (len(mine) - 1) + (SIDE if last else NEAR) if mine else 0
                y += max(LANE_PAD, room)
            lanes.append((top, y - top))
        return px, py, (x, y, lanes)

    # ---------- the ways ----------

    def _route_all(self):
        order = sorted(range(len(self.flow.arrows)), key=self._turn)
        size = len(self.xs) * len(self.ys)
        self.flat, self.upright, self.ports = bytearray(size), bytearray(size), set()
        ways = {}
        for n in order:
            self._try(n, ways)
        for n in [*order, *order]:  # now everybody knows where the others go
            if n in ways:
                self._mark(ways[n], 0)
                self.ports -= {ways[n][1], ways[n][2]}
                del ways[n]
            self._try(n, ways)
        return ways

    def _turn(self, n):
        arrow = self.flow.arrows[n]
        a, b = self.spots[arrow.start], self.spots[arrow.end]
        far = abs(a.column - b.column) + abs(a.row - b.row)
        return (arrow.start, arrow.end) in self.back, not arrow.main, far, n

    def _try(self, n, ways):
        if found := self._route(n):
            ways[n] = found
            self._mark(found, 1)
            self.ports |= {found[1], found[2]}

    def _mark(self, way, value):
        """The middle of a symbol stays free, because its ports say who comes in and goes out."""
        points = way[0]
        for one, two in pairwise(points):
            line = self.flat if one[1] == two[1] else self.upright
            low, high = sorted((one, two))
            for x in range(low[0], high[0] + 1):
                for y in range(low[1], high[1] + 1):
                    if (x, y) not in (points[0], points[-1]):
                        line[y * len(self.xs) + x] = value

    def _doors(self, n):
        """Where an arrow may begin: [(x, y, direction, port)]."""
        arrow = self.flow.arrows[n]
        spot, side = self.spots[arrow.start], self.exits[n]
        x = self.xs.index(("in", spot.column, 0))
        ports = [side]
        kind = self.flow.nodes[arrow.start].kind
        if kind == STEP and self._crosses(arrow):
            ports += [(DOWN, 0), (UP, 0)]
        for way, away in ports:
            port = arrow.start, way, away
            if port in self.ports or (way == DOWN and spot.store):
                continue
            yield x, self.ys.index(("in", spot.row, away)), way, port

    def _crosses(self, arrow):
        """True when an arrow may leave a box above or below: it goes back, or to somebody else."""
        back = (arrow.start, arrow.end) in self.back
        return back or self.pool(arrow.start) != self.pool(arrow.end)

    def pool(self, id_):
        row = self.spots[id_].row
        ends = zip(self.starts, self.lanes, strict=True)
        return next(lane.pool for start, lane in ends if row < start + lane.rows)

    def _door_in(self, id_, x, y, way):
        """The port where an arrow comes in here, or None when there is none or it's taken."""
        node, spot = self.flow.nodes[id_], self.spots[id_]
        side = {RIGHT: LEFT, DOWN: UP, UP: DOWN}.get(way)
        away = self.ys[y][2] if way == RIGHT else self.xs[x][2]
        port = id_, side, away
        if side is None or port in self.ports or port in self.taken:
            return None
        if away not in (spot.beside if way == RIGHT else spot.above):
            return None
        words = spot.lines and node.kind != STEP
        if side == DOWN and (spot.store or (words and spot.reach[3] > spot.box.h / 2)):
            return None
        if side == UP and words and spot.reach[2] > spot.box.h / 2:
            return None
        return port

    def _route(self, n):
        """The calmest way: short, few corners, few crossings. Returns its points and both ports."""
        arrow, wide, tall = self.flow.arrows[n], len(self.xs), len(self.ys)
        goal, back = self.spots[arrow.end], (arrow.start, arrow.end) in self.back
        px, py, owner, start, end = self.px, self.py, self.owner, arrow.start, arrow.end
        gx = px[self.xs.index(("in", goal.column, 0))]
        gy = py[self.ys.index(("in", goal.row, 0))]
        heap, best, came = [], {}, {}
        for x, y, way, port in self._doors(n):
            state = x, y, way
            best[state] = 0 if way == self.exits[n][0] else 30
            came[state] = None, port
            heappush(heap, (abs(px[x] - gx) + abs(py[y] - gy), best[state], state))
        while heap:
            _, cost, state = heappop(heap)
            if cost > best[state]:
                continue
            x, y, way = state
            here, before = y * wide + x, came[state][0]
            if owner[here] == end and before and owner[before[1] * wide + before[0]] != end:
                return self._way(state, came, self._door_in(end, x, y, way))
            inside, full = owner[here] == start, self.flat[here] or self.upright[here]
            for turn, (dx, dy) in enumerate(MOVES):
                a, b = x + dx, y + dy
                if turn == way ^ 1 or not (0 <= a < wide and 0 <= b < tall):
                    continue
                if turn != way and (inside or full):
                    continue
                there = b * wide + a
                line, other = (self.flat, self.upright) if dx else (self.upright, self.flat)
                id_ = owner[there]
                if line[there] or (id_ and id_ not in (start, end)):
                    continue
                if id_ == start and not inside:
                    continue
                price = cost
                if id_ == end:
                    if not self._door_in(id_, a, b, turn):
                        continue
                    price += BESIDE if (self.xs[a][2] if dy else self.ys[b][2]) else 0
                far = abs(px[a] - px[x]) + abs(py[b] - py[y])
                price += far * (BACKWARDS if turn == LEFT and not back else 1)
                price += CROSS if other[there] else 0
                price += BEND + self._off(turn, x, y) if turn != way else 0
                state2 = a, b, turn
                if price < best.get(state2, 1e9):
                    best[state2], came[state2] = price, (state, came[state][1])
                    heappush(heap, (price + abs(px[a] - gx) + abs(py[b] - gy), price, state2))
        return None

    def _off(self, turn, x, y):
        """Lines like the middle of a gap best."""
        line = self.xs[x] if turn in (UP, DOWN) else self.ys[y]
        return OFF * abs(line[2] - self.middle) if line[0] != "in" else 0

    def _way(self, state, came, into):
        points, port = [], came[state][1]
        while state:
            points.append(state[:2])
            state = came[state][0]
        points.reverse()
        kept = [points[0]]
        for one, here, two in zip(points, points[1:], points[2:], strict=False):
            if (one[0] == here[0]) != (here[0] == two[0]):
                kept.append(here)
        return [*kept, points[-1]], port, into

    # ---------- the finished sheet ----------

    def _sheet(self, ways, head):
        across, down = set(), set()
        for points, *_ in ways.values():
            for one, two in pairwise(points):
                if one[0] == two[0] and self.xs[one[0]][0] == "gap":
                    across.add(self.xs[one[0]])
                if one[1] == two[1] and self.ys[one[1]][0] != "in":
                    down.add(self.ys[one[1]])
        px, py, (wide, high, rows) = self._measure(across, down, head)
        for lane, (top, tall) in zip(self.lanes, rows, strict=True):
            lane.y, lane.h = top, tall
        for spot in self.spots.values():
            x, y, box = px["in", spot.column, 0], py["in", spot.row, 0], spot.box
            spot.box = Box(x - box.w / 2, y - box.h / 2, box.w, box.h)
            if spot.store:
                low = spot.store
                spot.store = Box(spot.box.x + low.x, spot.box.y + low.y, low.w, low.h)
        lines = {n: self._line(n, way, px, py) for n, way in ways.items()}
        sheet = FlowSheet(self.flow, "", self.lanes, self.spots, lines, {}, head, wide, high, {})
        for lane in self.lanes:
            if len(sheet.pools) <= lane.pool:
                sheet.pools.append(Box(0, lane.y, wide, lane.h))
            else:
                box = sheet.pools[lane.pool]
                sheet.pools[lane.pool] = Box(0, box.y, wide, lane.y + lane.h - box.y)
        return sheet

    def _line(self, n, way, px, py):
        points, out, into = way
        ends = [self._edge(*out), self._edge(*into)]
        inner = [(px[self.xs[x]], py[self.ys[y]]) for x, y in points[1:-1]]
        line = [ends[0], *inner, ends[1]]
        # The first and the last piece are straight, whatever the ports are.
        return [one for k, one in enumerate(line) if not k or one != line[k - 1]]

    def _edge(self, id_, side, away):
        """The point on the edge of a symbol. A diamond is nearer to its middle beside a corner."""
        box, (x, y) = self.spots[id_].box, self.spots[id_].middle
        slim = abs(away) if self.flow.nodes[id_].kind in (ASK, ALL) else 0
        far = (box.w if side in (LEFT, RIGHT) else box.h) / 2 - slim
        if side in (LEFT, RIGHT):
            return x + (far if side == RIGHT else -far), y + away
        return x + away, y + (far if side == DOWN else -far)


def _name_ways(sheet, exits):
    """The question at each diamond, and the names beside its corners."""
    for id_, spot in sheet.spots.items():
        node, (x, y), half = sheet.flow.nodes[id_], spot.middle, spot.box.w / 2
        out = {exits[n]: n for n, a in enumerate(sheet.flow.arrows) if a.start == id_}
        top = _over(half, {port: sheet.flow.arrows[n] for port, n in out.items()})
        if node.kind in (ASK, ALL) and spot.lines:
            high = WORD_LINE * len(spot.lines)
            if (UP, 0) not in out:
                _put(sheet, (id_, node.kind), spot.lines, x, y - top - high, "middle")
            elif (DOWN, 0) not in out:
                _put(sheet, (id_, node.kind), spot.lines, x, y + half + 7, "middle")
            else:
                _put(sheet, (id_, node.kind), spot.lines, x - 10, y - half + 4 - high, "end")
        elif node.kind in (START, END) and spot.lines:
            _put(sheet, (id_, node.kind), spot.lines, x, y + half + 6, "middle")
        tight = any(away for _, away in out)
        for (side, away), n in out.items():
            if not (name := sheet.flow.arrows[n].name):
                continue
            lines = way_words(name, tight)
            high = WORD_LINE * len(lines)
            if side == RIGHT:
                _put(sheet, (id_, n), lines, x + half + 9, y + away - 4 - high)
            else:
                low = y + half + 5 if side == DOWN else y - top - high
                _put(sheet, (id_, n), lines, x + 8, low)


def _put(sheet, key, lines, x, y, anchor="start"):
    wide = max(width(line, WORD) for line in lines)
    left = x - {"start": 0, "middle": wide / 2, "end": wide}[anchor]
    sheet.words[key] = Words(lines, Box(left, y, wide, WORD_LINE * len(lines)), anchor)
