# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Where the words on the arrows go.

A label sits on its own line, so nobody has to guess whose it is.
"""

from itertools import pairwise

from .causes import sign_box
from .measure import length
from .place import GROUP_PAD, NUMBER, UNIT, Box, label_width, title_width
from .runs import answers, numbers

TALL, TIP, CORNER = 20, 16, 8
LETTER = 24


def put_labels(drawing, boxes, borders, lines, short=(), wish=None):
    """Find a free spot for every label: {link key: Box}. No free spot: the label is left out.

    A link in `short` shows only one letter. Numbers of the main run stand before the words. With
    `wish`, {link key: middle}, a label tries that place first.
    """
    solid = [box.grow(3) for box in boxes.values()]
    for id_, border in borders.items():
        title = int(title_width(drawing.groups[id_].name)) + 12
        solid.append(Box(border.x + GROUP_PAD - 6, border.y + 8, title, 22))
    solid += [_tip(line) for line in lines.values()]
    solid += filter(None, (sign_box(drawing.parts[id_], box) for id_, box in boxes.items()))
    pieces = {key: [_strip(a, b) for a, b in pairwise(line)] for key, line in lines.items()}
    rims = [strip for b in borders.values() for strip in _rim(b)]
    free, steps, back = {}, numbers(drawing), answers(drawing)
    for key, line in lines.items():
        count = len(steps.get(key, ()))
        letter = LETTER + (NUMBER * count + 14 if count else 0)
        wide = letter if key in short else label_width(drawing.links[key].words, count)
        if wide:
            others = [strip for owner in pieces if owner != key for strip in pieces[owner]]
            small = [_tip(line[::-1])] if key in back else []
            free[key] = _free(line, wide, solid + others, rims, small)
            if wish and key in wish:
                x, y = wish[key]
                spot = Box(int(x - wide / 2), int(y - TALL / 2), wide, TALL)
                if not any(spot.hits(box) for box in solid + others):
                    free[key].insert(0, spot)
    order, best = sorted(free, key=lambda key: len(free[key])), {}
    for _ in range(6):
        spots = {}
        for key in order:
            taken = [spot.grow(3) for spot in spots.values()]
            spot = next((s for s in free[key] if not any(s.hits(o) for o in taken)), None)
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


def _free(line, wide, taken, rims, small=()):
    """The free spots on one line. The best is flat, near the middle, on no group border, and never
    on the `small` head of an answer when there is another one."""
    whole, walked, found = length(line), 0, []
    for a, b in pairwise(line):
        long = abs(a[0] - b[0]) + abs(a[1] - b[1])
        flat = a[1] == b[1]
        dx, dy = (b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])
        need = (wide if flat else TALL) / 2 + CORNER
        steps = [s for s in range(0, long + 1, UNIT // 2) if need <= s <= long - need]
        if steps:
            low_x, low_y = min(a[0], b[0]) - wide / 2 - 1, min(a[1], b[1]) - TALL / 2
            around = Box(low_x, low_y, abs(a[0] - b[0]) + wide + 2, abs(a[1] - b[1]) + TALL)
            near = [box for box in taken if box.hits(around)]
            borders = [box for box in rims if box.hits(around)]
        for step in steps:
            x, y = a[0] + dx * step, a[1] + dy * step
            spot = Box(int(x - wide / 2), int(y - TALL / 2), wide, TALL)
            if not any(spot.hits(box) for box in near):
                off = abs(walked + step - whole / 2) / whole + (0 if flat else 0.25)
                hides = any(spot.hits(box) for box in small)
                found.append((hides, any(spot.hits(box) for box in borders), off, x, y, spot))
        walked += long
    return [spot for *_, spot in sorted(found, key=lambda one: one[:5])]
