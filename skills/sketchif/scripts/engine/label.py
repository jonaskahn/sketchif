# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Where the words on the arrows go.

A label sits on its own line, so nobody has to guess whose it is.
"""

from itertools import pairwise

from .place import GROUP_PAD, KIND_SIZE, LABEL_SIZE, UNIT, Box
from .text import width

TALL, SIDE, TIP, CORNER = 20, 7, 16, 8


def put_labels(drawing, boxes, borders, lines):
    """Find a free spot for every label: {link key: Box}. No free spot: the label is left out."""
    solid = [box.grow(3) for box in boxes.values()]
    for id_, border in borders.items():
        title = int(width(drawing.groups[id_].name, KIND_SIZE)) + 12
        solid.append(Box(border.x + GROUP_PAD - 6, border.y + 8, title, 22))
    pieces = [(key, _strip(a, b)) for key, line in lines.items() for a, b in pairwise(line)]
    tips = [_tip(line) for line in lines.values()]
    rims = [strip for b in borders.values() for strip in _rim(b)]
    free = {
        key: sorted(
            (
                spot
                for spot in _candidates(
                    line, int(width(drawing.links[key].name, LABEL_SIZE)) + 2 * SIDE
                )
                if not any(spot.hits(box) for box in solid)
                and not any(spot.hits(tip) for tip in tips)
                and not any(spot.hits(strip) for owner, strip in pieces if owner != key)
            ),
            key=lambda spot: any(spot.hits(rim) for rim in rims),
        )
        for key, line in lines.items()
        if drawing.links[key].name
    }
    order, best = sorted(free, key=lambda key: len(free[key])), {}
    for _ in range(6):
        spots = {}
        for key in order:
            spot = next(
                (s for s in free[key] if not any(s.hits(o.grow(3)) for o in spots.values())), None
            )
            if spot:
                spots[key] = spot
        if len(spots) > len(best) or not best:
            best = spots
        missed = [key for key in order if key not in spots]
        if not missed:
            break
        order = missed + [key for key in order if key in spots]
    return best


def _strip(a, b):
    return Box(min(a[0], b[0]) - 3, min(a[1], b[1]) - 3, abs(a[0] - b[0]) + 6, abs(a[1] - b[1]) + 6)


def _rim(border):
    corners = (
        (border.x, border.y),
        (border.right, border.y),
        (border.right, border.bottom),
        (border.x, border.bottom),
    )
    return [_strip(a, b) for a, b in pairwise((*corners, corners[0]))]


def _tip(line):
    (x, y), (px, py) = line[-1], line[-2]
    dx, dy = (px > x) - (px < x), (py > y) - (py < y)
    return Box(
        min(x, x + dx * TIP) - 6 * abs(dy),
        min(y, y + dy * TIP) - 6 * abs(dx),
        TIP if dx else 12,
        TIP if dy else 12,
    )


def _length(line):
    return sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in pairwise(line))


def _candidates(line, wide):
    whole, walked, found = _length(line), 0, []
    for a, b in pairwise(line):
        long = abs(a[0] - b[0]) + abs(a[1] - b[1])
        flat = a[1] == b[1]
        dx, dy = (b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])
        need = (wide if flat else TALL) / 2 + CORNER
        for step in range(0, long + 1, UNIT // 2):
            if need <= step <= long - need:
                off = abs(walked + step - whole / 2) / whole
                middle = a[0] + dx * step, a[1] + dy * step
                found.append((off + (0 if flat else 0.25), middle))
        walked += long
    for _, (x, y) in sorted(found):
        yield Box(int(x - wide / 2), int(y - TALL / 2), wide, TALL)
