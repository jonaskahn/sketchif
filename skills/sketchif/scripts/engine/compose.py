# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Boxes, arrows and labels together. When something doesn't fit, everything gets more room."""

from dataclasses import dataclass

from .arrange import arrangements
from .label import put_labels
from .place import Box, group_boxes
from .route import draw_lines

MARGIN = 36
TRIES = (3, 2, 1)


@dataclass
class Sheet:
    """A finished drawing: every shape has its place."""

    boxes: dict[str, Box]
    borders: dict[str, Box]
    lines: dict[str, list]
    labels: dict[str, Box]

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
    """Draw with the least room that works. Saved places are never moved to win room."""
    best = None
    for room, tries in enumerate(TRIES[:1] if drawing.places else TRIES):
        boxes = arrangements(drawing, room)[0]
        borders = group_boxes(drawing, boxes)
        first = set()
        for _ in range(tries):
            lines = draw_lines(drawing, boxes, borders, first)
            sheet = Sheet(boxes, borders, lines, put_labels(drawing, boxes, borders, lines))
            lost = set(drawing.links) - set(lines)
            silent = {key for key in lines if drawing.links[key].name and key not in sheet.labels}
            missing = 10 * len(lost) + len(silent)
            if best is None or missing < best[0]:
                best = missing, sheet
            if not missing:
                return sheet
            if silent | lost <= first:
                break
            first |= silent | lost
    return best[1]
