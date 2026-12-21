# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Places from the top to the bottom, for `"shape": "tree"`.

Each step has a row. A box stands in the middle above everything that hangs below it, and who left
stands at the right of the step where that happened. The arrows of one box begin as one line and
part below it. A real tree has no crossing. When a box hangs below several others, the rows stay,
and `route.py` draws the arrows that have no straight way.
"""

import math
from collections import defaultdict
from itertools import combinations, pairwise

from .arrange import rows_of, untangle
from .causes import causes_of, sign_box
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
    title_box,
    up,
)
from .runs import numbers

SIBLING, COUSIN, BESIDE, STACK = 48, 72, 48, 24
TRUNK, STUB, WORDS = 24, 36, 60  # the line below a box, above a box, and one with words on it
TRACK, APART = 12, 24  # between two flat lines, and between two groups
HEAD = 38  # from the middle of the words to the end of their arrow
SIGN = 36  # the room for the sign of a box that needs causes
PORTS = 48
TURNS = 24


class Tree:
    """Who hangs below whom. `below` and `above` have the parts in the order of the data, `left`
    the ones who left at a step, and `rows` the others from the top to the bottom."""

    def __init__(self, drawing):
        self.drawing = drawing
        steps = numbers(drawing)
        self.words = {
            key: label_width(link.words, len(steps.get(key, ())))
            for key, link in drawing.links.items()
        }
        causes = set(causes_of(drawing))  # these stand below what they lead to
        while more := {one.end for one in drawing.links.values() if one.start in causes} - causes:
            causes |= more | {one.start for one in drawing.links.values() if one.end in more}
        self.ends = {
            key: (link.end, link.start) if link.end in causes else (link.start, link.end)
            for key, link in drawing.links.items()
        }
        self.signs = any("needs" in part.more for part in drawing.parts.values())
        into, out = defaultdict(list), defaultdict(list)
        for upper, lower in dict.fromkeys(self.ends.values()):
            out[upper].append(lower)
            into[lower].append(upper)
        self.left = defaultdict(list)
        for key, (upper, lower) in self.ends.items():
            if "why" in drawing.links[key].more and into[lower] == [upper] and not out[lower]:
                self.left[upper].append(lower)
        gone = {id_ for some in self.left.values() for id_ in some}
        self.ids = [id_ for id_ in drawing.parts if id_ not in gone]
        self.level, back = self._levels({id_: out[id_] for id_ in self.ids}, into)
        self.below = {
            id_: [n for n in out[id_] if n not in gone and (id_, n) not in back] for id_ in self.ids
        }
        self.above = {id_: [n for n in self.ids if id_ in self.below[n]] for id_ in self.ids}
        self.real = not back
        self.sizes = self._sizes()

    def _levels(self, out, into):
        """The row of each part, and the links that lead back up to where the way came from."""
        state, back, order = {}, set(), []

        def visit(id_):
            state[id_] = "open"
            for other in out[id_]:
                if state.get(other) == "open":
                    back.add((id_, other))
                elif other in out and other not in state:
                    visit(other)
            state[id_] = "done"
            order.insert(0, id_)

        for id_ in sorted(out, key=lambda id_: bool(into[id_])):
            if id_ not in state:
                visit(id_)
        level = dict.fromkeys(order, 0)
        for id_ in order:
            for other in out[id_]:
                if other in out and (id_, other) not in back:
                    level[other] = max(level[other], level[id_] + 1)
        for id_ in order:  # a box with nothing above it stands close to what hangs below it
            next_ = [level[other] for other in out[id_] if other in out]
            if next_ and not into[id_]:
                level[id_] = max(0, min(next_) - 1)
        return level, back

    def _sizes(self):
        """The boxes of a tree are equally wide, and as high as the others in their row. So nobody
        reads a meaning into a bigger one."""
        parts, show = self.drawing.parts, self.drawing.show
        own = {id_: part_size(part, show) for id_, part in parts.items()}
        aside = [id_ for some in self.left.values() for id_ in some]
        wide = self._width({id_: own[id_][0] for id_ in self.ids})
        high = defaultdict(int)
        for id_ in self.ids:
            high[self.level[id_]] = max(high[self.level[id_]], own[id_][1])
        sizes = {id_: (max(wide, own[id_][0]), high[self.level[id_]]) for id_ in self.ids}
        wide = self._width({id_: own[id_][0] for id_ in aside})
        return sizes | {id_: (max(wide, own[id_][0]), own[id_][1]) for id_ in aside}

    def _width(self, own):
        """The width of the widest one. Boxes with a saved place never move, so they only get as
        wide as they have room for."""
        wide = max(own.values(), default=0)
        spots = [place[:2] for id_, place in self.drawing.places.items() if id_ in own]
        for a, b in combinations(spots, 2):
            if abs(a[1] - b[1]) < 2 * STUB and abs(a[0] - b[0]) >= min(own.values()):
                wide = min(wide, abs(a[0] - b[0]) - APART)
        return max(0, wide // 24 * 24)

    # ---------- places ----------

    def boxes(self, room=0):
        """The place of every box, or None when the groups cut through the tree. Boxes with a saved
        place stay there."""
        found = self._fresh(room)
        if found and any(id_ in self.drawing.places for id_ in self.drawing.parts):
            return keep(self.drawing, self.sizes)
        return found

    def _fresh(self, room):
        """Places as if there were none before."""
        middle = self._forest() or self._mixed()
        rows = defaultdict(list)
        for id_ in self.ids:
            rows[self.level[id_]].append(id_)
        gap = TRUNK + SIGN * self.signs + 2 * UNIT * room
        gap += max(self._need(rows[n], middle) for n in rows)
        found, y = {}, 0
        for n in sorted(rows):
            if n and any(self._new_group(id_) for id_ in rows[n]):
                y += GROUP_TITLE + GROUP_PAD
            low = y
            for id_ in rows[n]:
                wide, high = self.sizes[id_]
                found[id_] = Box(middle[id_] - wide // 2, y, wide, high)
                low = max(low, y + high, self._put_left(found, id_))
            y = low + gap
        start = min(box.x for box in found.values())
        found = {id_: Box(b.x - start, b.y, b.w, b.h) for id_, b in found.items()}
        found = {id_: found[id_] for id_ in self.drawing.parts}
        return found if borders_ok(self.drawing, found, apart=UNIT) else None

    def _put_left(self, found, id_):
        """The ones who left stand one below the other. Returns how far down they reach."""
        box = found[id_]
        y = box.y
        for other in self.left[id_]:
            found[other] = Box(box.right + BESIDE, y, *self.sizes[other])
            y = found[other].bottom + STACK
        return y - STACK

    def _need(self, row, middle):
        """How much room the arrows into this row need: words, and flat lines above each other."""
        words = any(
            self.words[key]
            for key, (upper, lower) in self.ends.items()
            if lower in row and upper in self.level
        )
        spans = []
        for upper in {upper for id_ in row for upper in self.above[id_]}:
            some = [middle[upper], *(middle[id_] for id_ in self.below[upper] if id_ in row)]
            spans.append((min(some), max(some)))
        return (WORDS if words else STUB) + TRACK * max(0, max(_tracks(spans), default=0))

    def _new_group(self, id_):
        """True when an arrow from above goes over the border of a group."""
        parts = self.drawing.parts
        return any(parts[upper].group != parts[id_].group for upper in self.above[id_])

    def _reach(self, id_):
        """How far a box and what belongs to it reach: (to the left, to the right)."""
        half = self.sizes[id_][0] / 2
        words = [
            self.words[key] / 2 + 6 - SIBLING / 2
            for key, (_, lower) in self.ends.items()
            if lower == id_ and self.words[key]
        ]
        left = right = max(half, *words, 0)
        if self.left[id_]:
            right = half + BESIDE + max(self.sizes[other][0] for other in self.left[id_])
        return left, right

    def _apart(self, one, two):
        """The room between two neighbours in a row."""
        if self.drawing.parts[one].group != self.drawing.parts[two].group:
            return 2 * GROUP_PAD + APART
        return SIBLING if set(self.above[one]) & set(self.above[two]) else COUSIN

    def _forest(self):
        """The middle of each box in a tree, or nothing when it is too tangled for this. Every
        branch is as narrow as it can be, and its top stands exactly in the middle."""
        self.others = {id_: self._loose(id_) for id_ in self.ids}
        main = {id_: [n for n in self.above[id_] if n not in self.others[id_]] for id_ in self.ids}
        hung = {id_: [n for n in self.below[id_] if main[n] == [id_]] for id_ in self.ids}
        if not self.real or any(len(some) > 1 for some in main.values()):
            return None
        if any(self.others[id_] for some in hung.values() for id_ in some[1:-1]):
            return None  # these would have to come in from above, through the arrows of the others
        shift, from_ = {}, {}

        def visit(id_):
            """The edges of this branch in each row, from its top: {row: (left, id, right, id)}."""
            some = hung[id_]
            spots, edges = self._side_by_side([visit(other) for other in some])
            half = spots[-1] // 2 if spots else 0
            for other, spot in zip(some, spots, strict=True):
                shift[other], from_[other] = spot - half, id_
            edges = {n: (a - half, i, b - half, j) for n, (a, i, b, j) in edges.items()}
            left, right = self._reach(id_)
            own = [-left, id_, right, id_]
            for other in dict.fromkeys(some[-1:] + some[:1]):
                self._beside(id_, other, -1 if other != some[-1] else 1, own, shift, from_)
            edges[self.level[id_]] = tuple(own)
            return self._framed(id_, edges)

        def top(id_):
            edges = visit(id_)
            if above := self.others[id_]:
                rows = [{0: (-self._reach(n)[0], n, self._reach(n)[1], n)} for n in above]
                spots, hat = self._side_by_side(rows)
                half = spots[-1] // 2
                for other, spot in zip(above, spots, strict=True):
                    shift[other], from_[other] = spot - half, id_
                a, one, b, two = hat[0]
                edges[self.level[id_] - 1] = a - half, one, b - half, two
            return edges

        loose = {n for some in self.others.values() for n in some}
        tops = [id_ for id_ in self.ids if not main[id_] and id_ not in loose]
        shift.update(zip(tops, self._side_by_side([top(id_) for id_ in tops])[0], strict=True))

        def middle(id_):
            return shift[id_] + (middle(from_[id_]) if id_ in from_ else 0)

        return {id_: middle(id_) for id_ in self.ids}

    def _framed(self, id_, edges):
        """A whole branch in a group of its own needs all the room of its border, in every row."""
        groups, waiting, inside = self.drawing.parts, [id_], []
        while waiting:
            now = waiting.pop()
            inside.append(now)
            waiting += [*self.below.get(now, ()), *self.left.get(now, ())]
        own = {groups[n].group for n in inside}
        if len(own) > 1 or own == {None} or own == {groups[n].group for n in self.above[id_]}:
            return edges
        left, right = min(a for a, *_ in edges.values()), max(b for _, _, b, _ in edges.values())
        return dict.fromkeys(range(self.level[id_], len(self.ids)), (left, id_, right, id_))

    def _loose(self, id_):
        """The boxes above this one that hang on nothing else, when it has several."""
        above = self.above[id_]
        some = [n for n in above if not self.above[n] and self.below[n] == [id_]]
        return some if len(above) > 1 else []

    def _beside(self, id_, lower, side, own, shift, from_):
        """More boxes above `lower` stand in the row of `id_`, on the outer side of `lower`."""
        for n, other in enumerate(self.others[lower]):
            wide = self._reach(other)
            edge, near = (own[2], own[3]) if side > 0 else (-own[0], own[1])
            free = edge + self._apart(near, other) + wide[0 if side > 0 else 1]
            want = side * shift[lower] + self._step(lower) * (n + 0.5)
            shift[other], from_[other] = side * up(max(free, want), UNIT), id_
            if side > 0:
                own[2:] = shift[other] + wide[1], other
            else:
                own[:2] = shift[other] - wide[0], other

    def _side_by_side(self, branches):
        """Where the top of each branch stands, and the edges of all of them. First everything
        moves to the left, then to the right, and the place between both is even."""
        if not branches:
            return [], {}
        low = self._pack(branches)
        wide = up(low[-1], 24)  # so that the middle is on the grid
        turned = [
            {n: (-right, j, -left, i) for n, (left, i, right, j) in one.items()}
            for one in reversed(branches)
        ]
        high = [wide - spot for spot in reversed(self._pack(turned))]
        wish = [math.floor((a + b) / 2 / UNIT) * UNIT for a, b in zip(low, high, strict=True)]
        spots = self._pack(branches, [*wish[:-1], wide])
        edges = {}
        for spot, one in zip(spots, branches, strict=True):
            for n, (left, i, right, j) in one.items():
                first = edges.get(n, (left + spot, i))
                edges[n] = (*first[:2], right + spot, j)
        return spots, edges

    def _pack(self, branches, wish=None):
        """The first free place for each branch, or its wish when that is further away."""
        spots, edge = [], {}
        for index, one in enumerate(branches):
            spot = wish[index] if wish else 0
            for n, (left, id_, _, _) in one.items():
                if n in edge:
                    right, other = edge[n]
                    spot = max(spot, right + self._apart(other, id_) - left)
            spot = up(spot, UNIT)
            spots.append(spot)
            edge |= {n: (right + spot, id_) for n, (_, _, right, id_) in one.items()}
        return spots

    def _mixed(self):
        """The middle of each box when some hang below several others: near all of them."""
        ties = [(upper, lower, 0) for upper in self.ids for lower in self.below[upper]]
        rows, near = rows_of(self.ids, ties, self.level)
        rows = untangle(rows, near)
        friends = {n: near[n][0] + near[n][1] for row in rows for n in row}
        reach = {n: self._reach(n) if n in self.level else (0, 0) for n in friends}

        def step(a, b):
            both = a in self.level and b in self.level
            return reach[a][1] + reach[b][0] + (self._apart(a, b) if both else SIBLING)

        steps = [[step(a, b) for a, b in pairwise(row)] for row in rows]
        middle = {}
        for row, apart in zip(rows, steps, strict=True):
            for n, id_ in enumerate(row):
                middle[id_] = middle[row[n - 1]] + apart[n - 1] if n else 0
        lined = list(zip(rows, steps, strict=True))
        for turn in range(TURNS):
            for row, apart in lined if turn % 2 else reversed(lined):
                wish = [mean([middle[m] for m in friends[n]], middle[n]) for n in row]
                low, high = wish[:], wish[:]
                for n, far in enumerate(apart):
                    low[n + 1] = max(low[n + 1], low[n] + far)
                for n in reversed(range(len(apart))):
                    high[n] = min(high[n], high[n + 1] - apart[n])
                for n, id_ in enumerate(row):
                    middle[id_] = (low[n] + high[n]) / 2
        for row, apart in lined:
            for n, id_ in enumerate(row):
                least = middle[row[n - 1]] + apart[n - 1] if n else -math.inf
                middle[id_] = round(middle[id_] / UNIT) * UNIT
                if middle[id_] < least:
                    middle[id_] = up(least, UNIT)
        self._straighten(lined, middle)
        return middle

    def _straighten(self, lined, middle):
        """A box goes exactly to the middle of what hangs below it, or below what it hangs on, when
        its neighbours leave that much room. Long arrows at the edge of a row always do."""

        def gives(beside):
            return not any(id_ in self.level for id_ in beside)

        for side, order in ((self.below, reversed(lined)), (self.above, lined)):
            for row, apart in order:
                for n, id_ in enumerate(row):
                    some = [middle[m] for m in side.get(id_, ())]
                    if not some or (side is self.above and not self._hangs(id_)):
                        continue
                    want = math.floor((min(some) + max(some)) / 2 / UNIT) * UNIT
                    free = (gives(row[:n]) or want - middle[row[n - 1]] >= apart[n - 1]) and (
                        gives(row[n + 1 :]) or middle[row[n + 1]] - want >= apart[n]
                    )
                    if free:
                        middle[id_] = want

    def _hangs(self, id_):
        """True when a box can go below what it hangs on: the last one, or a link of a chain."""
        above, below = self.above[id_], self.below[id_]
        return not below or len(below) == len(above) == len(self.below[above[0]]) == 1

    def borders(self, found):
        """Groups that take whole rows are equally wide, like the parts of a form."""
        parts, rows = self.drawing.parts, defaultdict(set)
        for id_ in self.ids:
            rows[self.level[id_]].add(parts[id_].group)
        flat = all(group.group is None for group in self.drawing.groups.values())
        if not found or not flat or any(len(some) > 1 or None in some for some in rows.values()):
            return found
        left, right = min(b.x for b in found.values()), max(b.right for b in found.values())
        return {id_: Box(left, b.y, right - left, b.h) for id_, b in found.items()}

    # ---------- arrows ----------

    def ways(self, boxes, borders):
        """The arrows with a simple way: ({link key: points}, the sets that run as one line). The
        others are missing, and `route.py` looks for their way."""
        lines, sets = {}, []
        for keys, make in self._bundles(boxes):
            some = {key: line for key in keys if (line := make(key))}
            free = {k: li for k, li in some.items() if self._free(k, li, boxes, borders, lines)}
            lines |= free
            sets.append(frozenset(free))
        lines = {k: li if self._first(k) else li[::-1] for k, li in lines.items()}
        return lines, [one for one in sets if len(one) > 1]

    def joined(self, lines):
        """The arrows into each box with a sign: all of them come together under it."""
        return [
            frozenset(key for key in lines if self.drawing.links[key].end == part.id)
            for part in self.drawing.parts.values()
            if "needs" in part.more
        ]

    def _first(self, key):
        """True when the arrow points down, away from the top."""
        return self.ends[key][0] == self.drawing.links[key].start

    def _bundles(self, boxes):
        """The links that begin or end as one line, and how each one goes: [(keys, function)]."""
        first = {}
        for key, ends in self.ends.items():
            first.setdefault(ends, key)
        found, late = [], []
        for id_ in self.ids:
            if some := [first[id_, other] for other in self.left[id_]]:
                found.append(
                    (some, lambda key, id_=id_: self._aside(boxes, id_, self.ends[key][1]))
                )
            if self._gathers(id_):
                keys = [first[other, id_] for other in self.above[id_]]
                found.append((keys, lambda key: self._gather(boxes, *self.ends[key])))
            if keys := [first[id_, n] for n in self.below[id_] if not self._gathers(n)]:
                late.append((id_, keys))
        spans = []
        for id_, keys in late:
            some = [boxes[id_].middle[0], *(self._port(boxes, *self.ends[key]) for key in keys)]
            spans.append((min(some), max(some), min(boxes[self.ends[key][1]].y for key in keys)))
        for (_, keys), track in zip(late, _tracks(spans), strict=True):
            low = min(boxes[self.ends[key][1]].y for key in keys) - self._stub(keys) - TRACK * track
            found.append((keys, lambda key, low=low: self._hang(boxes, low, *self.ends[key])))
        return found

    def _gathers(self, id_):
        """True when the arrows into this box can come together, because each begins alone."""
        upper = self.above[id_]
        return len(upper) > 1 and all(self.below[other] == [id_] for other in upper)

    def _stub(self, keys):
        """How long the line above a box is. Words on one of them make room for all, and so does the
        border of a group."""
        words = any(self.words[k] for k, (upper, _) in self.ends.items() if upper in self.level)
        new = any(self._new_group(self.ends[key][1]) for key in keys)
        return WORDS if words or new else STUB

    def _port(self, boxes, upper, lower):
        """Where an arrow comes into a box: in the middle, or beside the arrows of the others."""
        others = sorted(self.above[lower], key=lambda id_: (boxes[id_].middle[0], id_))
        away = others.index(upper) - (len(others) - 1) / 2
        return int(boxes[lower].middle[0] + away * self._step(lower))

    def _step(self, id_):
        """How far apart the arrows into a box are: with room for their words, if there is some."""
        many = len(self.above[id_]) - 1
        words = max(self.words[key] for key, (_, lower) in self.ends.items() if lower == id_)
        for step in (up(max(PORTS, words + 6), PORTS // 2), PORTS):
            if many * step <= self.sizes[id_][0] - PORTS:
                return step
        return PORTS // 2

    def _hang(self, boxes, low, upper, lower):
        """From a box down to a flat line at `low`, and from there to one of the boxes below."""
        one, two = boxes[upper], boxes[lower]
        start, end = int(one.middle[0]), self._port(boxes, upper, lower)
        sign = SIGN if sign_box(self.drawing.parts[upper], one) else 0
        if low < one.bottom + UNIT + sign or two.y <= low:
            return None
        if start == end:
            return [(start, one.bottom), (end, two.y)]
        return [(start, one.bottom), (start, low), (end, low), (end, two.y)]

    def _gather(self, boxes, upper, lower):
        """Several boxes above one: their lines come together before they reach it."""
        one, two = boxes[upper], boxes[lower]
        words = any(self.words[key] for key, (_, end) in self.ends.items() if end == lower)
        low = max(boxes[id_].bottom for id_ in self.above[lower]) + (WORDS if words else STUB)
        start, end = int(one.middle[0]), int(two.middle[0])
        if two.y < low + TRUNK:
            return None
        if start == end:
            return [(start, one.bottom), (end, two.y)]
        return [(start, one.bottom), (start, low), (end, low), (end, two.y)]

    def _aside(self, boxes, upper, lower):
        """To the right, to the ones who left."""
        one, two = boxes[upper], boxes[lower]
        y, turn = int(one.middle[1]), one.right + BESIDE // 2
        if two.x <= turn:
            return None
        if two.y < y < two.bottom:
            return [(one.right, y), (two.x, y)]
        low = two.y + min(STUB, two.h // 2)
        return [(one.right, y), (turn, y), (turn, low), (two.x, low)]

    def _free(self, key, line, boxes, borders, lines):
        """True when nothing is in the way: no box, no name of a group, and no other line."""
        titles = [title_box(box, self.drawing.groups[id_].name) for id_, box in borders.items()]
        ends = self.ends[key]
        near = [box.grow(UNIT // 2) for id_, box in boxes.items() if id_ not in ends]
        for a, b in pairwise(line):
            piece = Box(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]))
            thick = piece.grow(1)
            if any(thick.hits(box) for box in (*near, *titles)):
                return False
        return not any(
            _along(one, two)
            for other in lines.values()
            for one in pairwise(line)
            for two in pairwise(other)
        )

    def spots(self, lines):
        """Where the words of each arrow stand: {link key: middle}. All words of a row are level."""
        found = {}
        for key, line in lines.items():
            upper, lower = self.ends[key]
            if not self.words[key] or lower not in self.level or upper not in self.level:
                continue
            line = line if self._first(key) else line[::-1]
            if self._gathers(lower):
                (x, y), (_, end) = line[:2]
                spot = x, y + WORDS // 2
            else:
                (_, end), (x, y) = line[-2:]
                spot = x, y - HEAD
            if line[0][1] < line[1][1] and abs(end - y) >= WORDS:
                found[key] = spot
        return found


def _tracks(spans):
    """How far up each flat line goes, so that no two of them lie on each other."""
    taken, found = [], []
    for span in spans:
        track = 0
        while any(
            track == other and span[0] <= two[1] and two[0] <= span[1] and span[2:] == two[2:]
            for other, two in taken
        ):
            track += 1
        taken.append((track, span))
        found.append(track)
    return found


def _along(one, two):
    """True when two pieces of line lie on each other, also only with their ends."""
    for axis in (0, 1):
        other = 1 - axis
        if one[0][axis] == one[1][axis] == two[0][axis] == two[1][axis]:
            low = max(min(one[0][other], one[1][other]), min(two[0][other], two[1][other]))
            return low <= min(max(one[0][other], one[1][other]), max(two[0][other], two[1][other]))
    return False


def notes(drawing):
    """Why a tree isn't drawn as one."""
    if drawing.shape != "tree" or Tree(drawing).boxes():
        return []
    return [
        "The groups cut through the tree, so it isn't drawn as one. Put whole rows or whole "
        "branches into a group."
    ]
