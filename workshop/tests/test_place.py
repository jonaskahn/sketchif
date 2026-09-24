# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest
from functools import cache

from engine.arrange import arrange
from engine.measure import crossings
from engine.model import build
from engine.place import UNIT, group_boxes
from engine.route import draw_lines
from tests.support import random_system

SEEDS = range(48)


@cache
def placed(seed):
    drawing = build(random_system(seed))
    return drawing, arrange(drawing)


def saved(data, boxes):
    return {**data, "places": {id_: [box.x, box.y] for id_, box in boxes.items()}}


class Places(unittest.TestCase):
    def assert_clear(self, boxes):
        seen = list(boxes.values())
        for i, box in enumerate(seen):
            self.assertEqual((box.x % UNIT, box.y % UNIT, box.w % UNIT, box.h % UNIT), (0, 0, 0, 0))
            self.assertFalse(any(box.hits(other) for other in seen[:i]))

    def test_no_box_covers_another(self):
        for seed in SEEDS:
            self.assert_clear(placed(seed)[1])

    def test_strangers_stay_outside_a_border(self):
        for seed in SEEDS:
            drawing, boxes = placed(seed)
            for id_, border in group_boxes(drawing, boxes).items():
                for part in drawing.parts.values():
                    if part.group is None:
                        self.assertFalse(border.hits(boxes[part.id]), (seed, id_, part.id))

    def test_a_new_part_moves_nobody(self):
        for seed in SEEDS:
            before = placed(seed)[1]
            data = saved(random_system(seed), before)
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

    def test_things_that_belong_together_stand_close(self):
        parts = {f"p{i}": f"Part {i}" for i in range(8)}
        links = {f"p0 > p{i}": "" for i in range(1, 8)}
        boxes = arrange(build({"parts": parts, "links": links}))
        wide = max(b.right for b in boxes.values()) - min(b.x for b in boxes.values())
        high = max(b.bottom for b in boxes.values()) - min(b.y for b in boxes.values())
        self.assertLess(wide * high, 700 * 500)


if __name__ == "__main__":
    unittest.main()
