# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Boxes, arrows and labels together.

Nobody can see from the boxes alone how the arrows will look. So a few arrangements are
drawn, and the calmest one stays. Saved places are never moved to win room.
"""

from dataclasses import dataclass, field

from .arrange import arrangements
from .label import put_labels
from .measure import unrest
from .place import Box, group_boxes
from .route import draw_lines

MARGIN = 36
ROOMS, DRAFTS, FINALS = 3, 4, 2
LOST = 1000


@dataclass
class Sheet:
    """A finished drawing: every shape has its place."""

    boxes: dict[str, Box]
    borders: dict[str, Box]
    lines: dict[str, list]
    labels: dict[str, Box] = field(default_factory=dict)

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


def compose(drawing):
    """The calmest drawing that shows every arrow."""
    if drawing.places:
        [boxes] = arrangements(drawing)
        return _fill(drawing, boxes, ROOMS)[1]
    best = None
    for room in range(ROOMS):
        for boxes in _promising(drawing, room):
            now = _fill(drawing, boxes, ROOMS - room)
            if best is None or _score(*now) < _score(*best):
                best = now
        if not best[0]:
            break
    return best[1]


def _promising(drawing, room):
    """The best arrangements, after a quick look at how their arrows would go."""
    found = []
    for boxes in arrangements(drawing, room, DRAFTS):
        borders = group_boxes(drawing, boxes)
        sheet = Sheet(boxes, borders, draw_lines(drawing, boxes, borders, draft=True))
        found.append((_score(len(drawing.links) - len(sheet.lines), sheet), len(found), boxes))
    return [boxes for *_, boxes in sorted(found, key=lambda one: one[:2])[:FINALS]]


def _score(missing, sheet):
    return LOST * missing + unrest(sheet.lines, sheet.frame)


def _fill(drawing, boxes, tries):
    """Arrows and labels for these boxes: (how much is missing, sheet)."""
    borders, first, best = group_boxes(drawing, boxes), set(), None
    for _ in range(tries):
        lines = draw_lines(drawing, boxes, borders, first)
        sheet = Sheet(boxes, borders, lines, put_labels(drawing, boxes, borders, lines))
        lost = set(drawing.links) - set(lines)
        silent = {key for key in lines if drawing.links[key].name and key not in sheet.labels}
        missing = 10 * len(lost) + len(silent)
        if best is None or missing < best[0]:
            best = missing, sheet
        if not missing or silent | lost <= first:
            break
        first |= silent | lost
    return best
