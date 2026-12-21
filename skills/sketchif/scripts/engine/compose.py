# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Boxes, arrows and labels together.

Nobody can see from the boxes alone how the arrows will look. So a few arrangements are
drawn, and the calmest one stays. Saved places are never moved to win room.
"""

from dataclasses import dataclass, field, replace
from itertools import pairwise
from string import ascii_uppercase

from .arrange import arrangements
from .label import put_labels
from .measure import unrest
from .mirror import across
from .place import GROUP_TITLE, UNIT, Box, borders_ok, group_boxes, up
from .route import draw_lines
from .runs import numbers, touches
from .tree import Tree
from .words import in_its_words, is_rtl

MARGIN = 36
ROOMS, TRIES, DRAFTS, FINALS = 2, 3, 6, 3
ROOMS_OF_A_TREE = 3
LONGEST_GAP = 4
LOST = 1000
TURNED = 4


@dataclass
class Sheet:
    """A finished drawing: every shape has its place.

    Words that fit nowhere on their arrow have a letter in `keys`, or none, and stand below. The
    links in one of the `bundles` run as one line for a while. `wish` has the best place for words.
    """

    boxes: dict[str, Box]
    borders: dict[str, Box]
    lines: dict[str, list]
    labels: dict[str, Box] = field(default_factory=dict)
    keys: dict[str, str] = field(default_factory=dict)
    bundles: list[frozenset] = field(default_factory=list)
    wish: dict[str, tuple] = field(default_factory=dict)

    @property
    def frame(self):
        """The smallest box around everything, with a margin."""
        shapes = [*self.boxes.values(), *self.borders.values(), *self.labels.values()]
        xs = [v for b in shapes for v in (b.x, b.right)] + [
            x for line in self.lines.values() for x, _ in line
        ]
        ys = [v for b in shapes for v in (b.y, b.bottom)] + [
            y for line in self.lines.values() for _, y in line
        ]
        x, y = min(xs) - MARGIN, min(ys) - MARGIN
        return Box(x, y, max(xs) + MARGIN - x, max(ys) + MARGIN - y)


@in_its_words
def compose(drawing):
    """The calmest drawing that shows every arrow. Where people read from right to left, a new one
    goes that way too. Boxes that have a place already stay there."""
    sheet = _composed(drawing)
    if not is_rtl():
        return sheet
    frame, kept = sheet.frame, any(id_ in drawing.places for id_ in drawing.parts)
    return across(sheet, 0 if kept else up(2 * frame.x + frame.w, UNIT))


def _composed(drawing):
    if drawing.shape == "tree":
        if sheet := _as_tree(drawing):
            return sheet
        drawing = replace(drawing, shape="wide")
    if drawing.places:
        [boxes] = arrangements(drawing)
        return _with_letters(drawing, _fill(drawing, boxes, TRIES)[1])
    best, shape = None, drawing.shape
    for room in range(ROOMS):
        for boxes in _promising(drawing, room):
            now = _tighter(drawing, *_fill(drawing, boxes, TRIES - room))
            if best is None or _score(shape, *now) < _score(shape, *best):
                best = now
        if not best[0]:
            break
    return _with_letters(drawing, _facing(drawing, *best))


def _as_tree(drawing):
    """The drawing from the top to the bottom, or None when its groups cut through the tree."""
    tree, best = Tree(drawing), None
    for room in range(1 if drawing.places else ROOMS_OF_A_TREE):
        boxes = tree.boxes(room)
        if not boxes:
            return None
        borders = tree.borders(group_boxes(drawing, boxes))
        ways, bundles = tree.ways(boxes, borders)
        lines = draw_lines(drawing, boxes, borders, fixed=ways)
        bundles += tree.joined(lines)
        sheet = Sheet(boxes, borders, lines, bundles=bundles, wish=tree.spots(ways))
        sheet.labels = put_labels(drawing, boxes, borders, lines, wish=sheet.wish)
        missing = 10 * (len(drawing.links) - len(lines)) + len(_silent(drawing, sheet))
        if best is None or missing < best[0]:
            best = missing, sheet
        if not missing:
            break
    return _with_letters(drawing, best[1])


def _promising(drawing, room):
    """The best arrangements, after a quick look at how their arrows would go."""
    found = []
    for boxes in arrangements(drawing, room, DRAFTS):
        borders = group_boxes(drawing, boxes)
        sheet = _squeezed(Sheet(boxes, borders, draw_lines(drawing, boxes, borders, draft=True)))
        found.append(
            (_score(drawing.shape, len(drawing.links) - len(sheet.lines), sheet), len(found), boxes)
        )
    return [boxes for *_, boxes in sorted(found, key=lambda one: one[:2])[:FINALS]]


def _score(shape, missing, sheet):
    return LOST * missing + unrest(sheet.lines, sheet.frame, shape)


def _fill(drawing, boxes, tries):
    """Arrows and labels for these boxes: (how much is missing, sheet)."""
    borders, first, best = group_boxes(drawing, boxes), set(numbers(drawing)), None
    for _ in range(tries):
        lines = draw_lines(drawing, boxes, borders, first)
        sheet = Sheet(boxes, borders, lines, put_labels(drawing, boxes, borders, lines))
        lost = set(drawing.links) - set(lines)
        silent = set(_silent(drawing, sheet))
        missing = 10 * len(lost) + len(silent)
        if best is None or missing < best[0]:
            best = missing, sheet
        if not missing or silent | lost <= first:
            break
        first |= silent | lost
    return best


def _silent(drawing, sheet):
    steps = numbers(drawing)
    return [
        key
        for key in sheet.lines
        if (drawing.links[key].words or key in steps) and key not in sheet.labels
    ]


def _with_letters(drawing, sheet):
    """Words that have no room on their arrow become a letter. Not even that: no label at all."""
    short = []
    while more := [key for key in _silent(drawing, sheet) if key not in short]:
        short += more
        sheet.labels = put_labels(
            drawing, sheet.boxes, sheet.borders, sheet.lines, short, sheet.wish
        )
    seen = [key for key in short if key in sheet.labels and drawing.links[key].words]
    sheet.keys = {key: "" for key in short} | {
        key: ascii_uppercase[i % 26] * (i // 26 + 1) for i, key in enumerate(seen)
    }
    return sheet


def _facing(drawing, missing, sheet):
    """People read from the left, and a tall drawing from the top. So the start goes there."""
    tall = drawing.shape == "tall"
    middle = {id_: box.middle[tall] for id_, box in sheet.boxes.items()}
    lean = sum(middle[link.end] - middle[link.start] for link in drawing.links.values())
    if drawing.runs:
        first = touches(next(iter(drawing.runs.values())).steps[0], drawing)[0]
        lean = sum(middle.values()) / len(middle) - middle[first]
    if lean >= 0:
        return sheet
    if tall:
        high = max(box.bottom for box in sheet.boxes.values())
        turned = {id_: Box(b.x, high - b.bottom, b.w, b.h) for id_, b in sheet.boxes.items()}
    else:
        wide = max(box.right for box in sheet.boxes.values())
        turned = {id_: Box(wide - b.right, b.y, b.w, b.h) for id_, b in sheet.boxes.items()}
    if not borders_ok(drawing, turned):
        return sheet
    lost, other = _tighter(drawing, *_fill(drawing, turned, TRIES))
    better = _score(drawing.shape, lost, other) <= _score(drawing.shape, missing, sheet) + TURNED
    return other if better else sheet


def _tighter(drawing, missing, sheet):
    """The same drawing without its empty stripes, when every label still finds a spot."""
    tight = _squeezed(sheet)
    tight.labels = put_labels(drawing, tight.boxes, tight.borders, tight.lines)
    return missing, tight if len(tight.labels) >= len(sheet.labels) else sheet


def _squeezed(sheet):
    """Take out empty stripes. Nothing changes its order, so no new crossing can appear."""
    across = _cuts(
        [(b.x, b.right) for b in sheet.boxes.values()]
        + [(b.x, b.x + GROUP_TITLE) for b in sheet.borders.values()]
        + [(b.right, b.right) for b in sheet.borders.values()]
        + [(a[0], b[0]) for li in sheet.lines.values() for a, b in pairwise(li) if a[0] == b[0]]
    )
    down = _cuts(
        [(b.y, b.bottom) for b in sheet.boxes.values()]
        + [(b.y, b.y + GROUP_TITLE) for b in sheet.borders.values()]
        + [(b.bottom, b.bottom) for b in sheet.borders.values()]
        + [(a[1], b[1]) for li in sheet.lines.values() for a, b in pairwise(li) if a[1] == b[1]]
    )

    def shift(b):
        x, y = across[b.x], down[b.y]
        return Box(x, y, across[b.right] - x, down[b.bottom] - y)

    return Sheet(
        {id_: shift(box) for id_, box in sheet.boxes.items()},
        {id_: shift(box) for id_, box in sheet.borders.items()},
        {key: [(across[x], down[y]) for x, y in line] for key, line in sheet.lines.items()},
    )


def _cuts(busy):
    """The new place of every grid line, when no empty stripe is longer than LONGEST_GAP."""
    full = {cell for low, high in busy for cell in range(low // UNIT, high // UNIT + 1)}
    moved, gone, empty = {}, 0, 0
    for cell in range(min(full), max(full) + 1):
        empty = 0 if cell in full else empty + 1
        gone += empty > LONGEST_GAP
        moved[cell * UNIT] = (cell - gone - min(full)) * UNIT
    return moved
