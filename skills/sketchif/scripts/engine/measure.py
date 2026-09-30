# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Numbers that say how calm a finished drawing is."""

from itertools import combinations, pairwise

from .arrange import page_size

CROSSING, CORNER, FAR = 4, 0.7, 400


def crossings(lines):
    """Every place where two arrows cross: [(link, other link, (x, y))]."""
    flat, upright = {}, {}
    for key, line in lines.items():
        for a, b in pairwise(line):
            across = a[1] == b[1]
            low, high = sorted((a[0], b[0]) if across else (a[1], b[1]))
            (flat if across else upright).setdefault(key, []).append(
                (a[1 if across else 0], low, high)
            )
    return [
        (one, two, (x, y))
        for one, two in combinations(lines, 2)
        for level, stand in ((one, two), (two, one))
        for y, left, right in flat.get(level, ())
        for x, top, bottom in upright.get(stand, ())
        if left < x < right and top < y < bottom
    ]


def length(line):
    """How long an arrow is."""
    return sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in pairwise(line))


def unrest(lines, frame, shape="wide"):
    """How hard the eye has to work: crossings, corners, long ways and a big page."""
    corners = sum(len(line) - 2 for line in lines.values())
    far = sum(map(length, lines.values()))
    return (
        CROSSING * len(crossings(lines))
        + CORNER * corners
        + far / FAR
        + page_size(frame.w, frame.h, shape)
    )
