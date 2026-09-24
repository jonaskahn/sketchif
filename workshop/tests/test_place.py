# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine.arrange import arrange
from engine.measure import crossings
from engine.model import build
from engine.place import UNIT, group_boxes
from engine.route import draw_lines
from tests.support import random_system


def saved(data, boxes):
    return {**data, "places": {id_: [box.x, box.y] for id_, box in boxes.items()}}


class Places(unittest.TestCase):
    def assert_clear(self, boxes):
        seen = list(boxes.values())
        for i, box in enumerate(seen):
            self.assertEqual((box.x % UNIT, box.y % UNIT, box.w % UNIT, box.h % UNIT), (0, 0, 0, 0))
            self.assertFalse(any(box.hits(other) for other in seen[:i]))

    def test_no_box_covers_another(self):
        for seed in range(120):
            self.assert_clear(arrange(build(random_system(seed))))

    def test_strangers_stay_outside_a_border(self):
        for seed in range(120):
            drawing = build(random_system(seed))
            boxes = arrange(drawing)
            for id_, border in group_boxes(drawing, boxes).items():
                for part in drawing.parts.values():
                    if part.group is None:
                        self.assertFalse(border.hits(boxes[part.id]), (seed, id_, part.id))

    def test_a_new_part_moves_nobody(self):
        for seed in range(40):
            data = random_system(seed)
            before = arrange(build(data))
            data = saved(data, before)
            data["parts"]["new"] = {"name": "Cache", "is": "store"}
            data["links"]["p0 > new"] = "reads"
            after = arrange(build(data))
            self.assertEqual({k: after[k] for k in before}, before)
            self.assert_clear(after)

    def test_a_longer_name_never_covers_a_neighbour(self):
        data = {"parts": {"a": "A", "b": "B"}, "places": {"a": [0, 0, "you"], "b": [156, 0]}}
        data["parts"]["a"] = "A very long name that needs much more space"
        boxes = arrange(build(data))
        self.assertEqual((boxes["a"].x, boxes["a"].y), (0, 0))
        self.assert_clear(boxes)


class Calm(unittest.TestCase):
    def test_the_same_data_gives_the_same_picture(self):
        data = random_system(12)
        self.assertEqual(arrange(build(data)), arrange(build(data)))

    def test_neighbours_swap_when_their_arrows_cross(self):
        ends = {"a": "z", "b": "y", "c": "x"}
        data = {
            "parts": {id_: id_ for id_ in "abcxyz"},
            "links": {f"{a} > {b}": "" for a, b in ends.items()},
        }
        drawing = build(data)
        boxes = arrange(drawing)
        lines = draw_lines(drawing, boxes, {})
        self.assertEqual(crossings(lines), [])


if __name__ == "__main__":
    unittest.main()
