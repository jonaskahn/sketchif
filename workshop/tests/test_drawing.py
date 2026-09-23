# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import os
import re
import unittest
import xml.etree.ElementTree as xml

from engine.check import problems
from engine.compose import compose
from engine.look import PLAIN, full_look
from engine.model import build
from engine.paint import paint
from tests.support import random_system

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:24").split(":"))


class RandomSystems(unittest.TestCase):
    """`make test.wide` checks more of them."""

    def test_nothing_is_covered_crossed_out_or_lost(self):
        crowded = 0
        for seed in range(FIRST, LAST):
            drawing = build(random_system(seed))
            found = problems(drawing, compose(drawing))
            words = [p for p in found if p.startswith("No free spot for the words")]
            self.assertEqual([p for p in found if p not in words], [], f"system {seed}")
            crowded += len(words)
        self.assertLessEqual(crowded, 0.1 * (LAST - FIRST))

    def test_an_added_part_leaves_the_old_ones_alone(self):
        for seed in range(FIRST, min(LAST, FIRST + 8)):
            data = random_system(seed)
            before = compose(build(data)).boxes
            data["places"] = {id_: [box.x, box.y] for id_, box in before.items()}
            data["parts"]["new"] = {"name": "Cache", "is": "store"}
            data["links"]["p1 > new"] = "reads"
            drawing = build(data)
            sheet = compose(drawing)
            self.assertEqual({id_: sheet.boxes[id_] for id_ in before}, before)
            self.assertEqual([p for p in problems(drawing, sheet) if "No free spot" not in p], [])


class Groups(unittest.TestCase):
    def test_many_groups_inside_each_other(self):
        groups = {f"g{i}": {"name": f"Level {i}", "in": f"g{i - 1}"} for i in range(1, 7)}
        data = {
            "groups": {"g0": "Level 0", **groups},
            "parts": {"a": {"name": "A", "in": "g6"}, "b": {"name": "B", "in": "g3"}, "c": "C"},
            "links": {"a > b": "asks", "c > a": "reads", "b > c": "writes"},
        }
        drawing = build(data)
        self.assertEqual(problems(drawing, compose(drawing)), [])


class Svg(unittest.TestCase):
    def test_words_cannot_break_out(self):
        nasty = '<script>alert("x")</script>&'
        drawing = build(
            {"title": nasty, "parts": {"a": nasty, "b": "B"}, "links": {"a > b": nasty}}
        )
        svg = paint(drawing, compose(drawing), full_look({}))
        self.assertNotIn("<script", svg)
        xml.fromstring(svg)

    def test_every_part_and_link_can_be_found(self):
        data = random_system(3)
        drawing = build(data)
        svg = paint(drawing, compose(drawing), full_look({}))
        self.assertEqual(set(re.findall(r'data-part="([^"]+)"', svg)), set(data["parts"]))
        self.assertEqual(len(re.findall(r'class="link"', svg)), len(data["links"]))


class Look(unittest.TestCase):
    def looks(self, look):
        drawing = build({"parts": {"a": "A"}, "look": look})
        return problems(drawing, compose(drawing))

    def test_the_plain_look_is_readable(self):
        self.assertEqual(self.looks({}), [])

    def test_weak_contrast_is_found(self):
        self.assertTrue(self.looks({"day": {**PLAIN["day"], "ink": "#BBBBBB"}}))

    def test_a_look_cannot_carry_code(self):
        self.assertTrue(self.looks({"font": 'x"><script>'}))
        self.assertTrue(self.looks({"icons": {"db": 'M0 0"/><script>'}}))
        self.assertTrue(self.looks({"day": {"page": "red;}"}}))


if __name__ == "__main__":
    unittest.main()
