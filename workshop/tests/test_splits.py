# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Runs that split into several ways, and meet again."""

import re
import unittest

from engine import change, check, compare, lanes, runs, steps
from engine.compose import compose
from engine.look import full_look
from engine.model import DrawingError, build
from formats.data import to_text

from .support import LOOK


def step(on, say="One thing.", **more):
    return {"on": on, "say": say, **more}


def drawing(*table, **more):
    links = ("app > node", "node > a", "node > b", "a > out", "b > out", "out > app")
    return {
        "title": "Ways",
        "parts": {id_: id_.upper() for id_ in ("app", "node", "a", "b", "out")},
        "links": {key: {"name": "x", "answer": "y"} for key in links},
        "runs": {"r": {"name": "Run", "steps": list(table)}},
        **more,
    }


RACE = {
    "together": [
        [step("node > a", takes="4 s"), step("a > out", takes="1 ms")],
        [step("node > b", takes="1 s"), step("b > out", takes="1 ms")],
    ],
    "wait": "first",
}
BOTH = {"together": [step("node > a", takes="10 ms"), step("node > b", takes="30 ms")]}


class Data(unittest.TestCase):
    def numbers(self, *table):
        return [(s.number, s.moment, s.way) for s in build(drawing(*table)).runs["r"].steps]

    def test_ways_together_share_their_number_and_their_moment(self):
        self.assertEqual(
            self.numbers(step("app > node"), RACE, step("out > app")),
            [("1", 0, 0), ("2a", 1, 0), ("2b", 1, 1), ("3a", 2, 0), ("3b", 2, 1), ("4", 3, 0)],
        )

    def test_ways_in_turn_come_one_by_one(self):
        self.assertEqual(
            self.numbers({"in turn": BOTH["together"]}, step("app < node")),
            [("1a", 0, 0), ("1b", 1, 1), ("2", 2, 0)],
        )

    def test_wrong_splits_are_explained(self):
        wrong = {
            "2 to 8 ways": {"together": [step("node > a")]},
            "one step or a list": {"together": [step("node > a"), []]},
            "can't split again": {"together": [step("node > a"), [BOTH]]},
            '"wait" can be': {**BOTH, "wait": "some"},
            "always wait for all": {"in turn": BOTH["together"], "wait": "first"},
        }
        for said, table in wrong.items():
            with self.assertRaises(DrawingError) as caught:
                build(drawing(table))
            self.assertIn(said, str(caught.exception))

    def test_the_file_has_a_line_for_each_step(self):
        text = to_text(drawing(step("app > node"), RACE))
        self.assertEqual(text.count('"on":'), 5)
        self.assertEqual(max(line.count('"on":') for line in text.splitlines()), 1)

    def test_a_part_that_goes_takes_its_steps_along(self):
        data = drawing(step("app > node"), RACE, step("out > app"))
        after, said = change.change(data, {"parts": {"a": None}})
        self.assertEqual(len(build(after).runs["r"].steps), 4)
        self.assertFalse(build(after).runs["r"].splits, "one way left is a plain list again")
        self.assertIn('run "r": steps removed with their part or link: 2', said)


class Truth(unittest.TestCase):
    def test_real_time_counts_ways_once(self):
        def total(split):
            one = drawing(step("app > node", takes="2 ms"), split, step("app < node", takes="1 ms"))
            return runs.clock(build(one).runs["r"])[-1]

        self.assertEqual(total(BOTH), (33, True))
        self.assertEqual(total({**BOTH, "wait": "first"}), (13, True))
        self.assertEqual(total({"in turn": BOTH["together"]}), (43, True))

    def test_one_way_is_enough(self):
        found = build(drawing(step("app > node"), RACE, step("out > app")))
        run = found.runs["r"]
        self.assertEqual(runs.walk(run, found, {"a"}).result, runs.CHANGED)
        self.assertEqual(runs.walk(run, found, {"a", "b"}).result, runs.UNKNOWN)
        self.assertEqual(runs.ahead(run, 0), 1)

    def test_all_ways_are_needed(self):
        found = build(drawing(step("app > node"), BOTH, step("app < node")))
        self.assertEqual(runs.walk(found.runs["r"], found, {"b"}).result, runs.UNKNOWN)

    def test_a_way_that_never_comes_back_is_told(self):
        lost = {"together": [step("node > a"), [step("node > b"), step("b > out")]]}
        found = build(drawing(step("app > node"), lost, step("out > app")))
        said = check._jumps(found.runs["r"], found)
        self.assertEqual(len(said), 1)
        self.assertIn("the way of step 2a never comes to OUT, where step 4 begins", said[0])
        self.assertFalse(check._jumps(build(drawing(step("app > node"), RACE)).runs["r"], found))

    def test_a_run_can_begin_with_several_parts(self):
        found = build(drawing({"together": [step("a > out"), step("b > out")]}, step("out > app")))
        self.assertFalse(check._jumps(found.runs["r"], found))
        self.assertEqual(runs.walk(found.runs["r"], found, {"b"}).say, runs.NEVER)

    def test_compare_sees_ways(self):
        before = build(drawing(step("app > node"), *BOTH["together"]))
        after = build(drawing(step("app > node"), BOTH))
        self.assertEqual(
            compare.compare(before, after).runs["r"].what, ["its steps go together in another way"]
        )


class Pictures(unittest.TestCase):
    def setUp(self):
        self.drawing = build(drawing(step("app > node"), RACE, step("out > app")))
        self.look = full_look(LOOK)

    def test_the_steps_say_how_the_ways_go(self):
        svg = steps.paint_steps(self.drawing, self.drawing.runs["r"], self.look)
        self.assertIn("At the same time. The first one is enough.", svg)
        for number in ("2a", "2b", "3a", "3b"):
            self.assertIn(f">{number}</text>", svg)

    def test_lanes_put_ways_side_by_side_and_no_arrow_crosses_a_box(self):
        svg = lanes.paint_lanes(self.drawing, self.drawing.runs["r"], self.look)
        press = r'class="press" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"'
        boxes = [tuple(map(float, one)) for one in re.findall(press, svg)]
        self.assertEqual(len(boxes), 6)
        for way in re.findall(r'class="then" d="M([^"]+)"', svg):
            spots = [tuple(map(float, p.split())) for p in re.findall(r"[\d.]+ [\d.]+", way)]
            for (a, b), (c, d) in zip(spots, spots[1:], strict=False):
                for x, y, w, h in boxes:
                    inside = min(a, c) < x + w - 1 and max(a, c) > x + 1
                    self.assertFalse(inside and min(b, d) < y + h - 1 and max(b, d) > y + 1)

    def test_the_map_has_the_numbers(self):
        self.assertEqual(runs.numbers(self.drawing)["node > b"], ["2b"])
        self.assertTrue(compose(self.drawing))


if __name__ == "__main__":
    unittest.main()
