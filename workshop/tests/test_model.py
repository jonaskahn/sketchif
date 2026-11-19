# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine.model import DrawingError, build, time_ms
from engine.runs import answers


def small(**more):
    return {
        "parts": {"a": "App", "b": {"name": "Data", "is": "store"}},
        "links": {"a > b": "SQL"},
        **more,
    }


class ShortForms(unittest.TestCase):
    def test_a_name_is_enough(self):
        drawing = build(small())
        self.assertEqual(drawing.parts["a"].name, "App")
        self.assertEqual((drawing.links["a > b"].start, drawing.links["a > b"].end), ("a", "b"))

    def test_a_fact_keeps_its_source(self):
        data = small()
        data["parts"]["a"] = {
            "facts": {"Owner": ["Web team", "README.md"], "Runs on": None, "Port": 80}
        }
        owner, runs_on, port = build(data).parts["a"].facts
        self.assertEqual((owner.value, owner.source), ("Web team", "README.md"))
        self.assertIsNone(runs_on.value)
        self.assertEqual((port.value, port.source), ("80", None))

    def test_a_step_can_go_back_or_stay_inside(self):
        steps = [
            {"on": "a > b", "say": "asks"},
            {"on": "b", "say": "looks"},
            {"on": "a < b", "say": "answers"},
        ]
        run = build(small(runs={"r": {"steps": steps}})).runs["r"]
        self.assertEqual(
            [(s.link, s.part, s.back) for s in run.steps],
            [("a > b", None, False), (None, "b", False), ("a > b", None, True)],
        )

    def test_a_step_needs_a_real_link(self):
        with self.assertRaises(DrawingError):
            build(small(runs={"r": {"steps": [{"on": "b > a", "say": "wrong way"}]}}))

    def test_a_sender_waits_unless_the_data_says_no(self):
        links = {"a > b": {"name": "event", "waits": False}, "b > a": "asks"}
        drawing = build({"parts": {"a": "A", "b": "B"}, "links": links})
        self.assertEqual([link.waits for link in drawing.links.values()], [False, True])

    def test_waits_is_true_or_false(self):
        with self.assertRaises(DrawingError):
            build(small(links={"a > b": {"waits": "no"}}))

    def test_a_place_is_two_numbers(self):
        for place in ("x", [1], ["a", 2], [True, 2], [1e9, 0], None):
            with self.assertRaises(DrawingError, msg=place):
                build(small(places={"a": place}))
        self.assertEqual(build(small(places={"gone": "x"})).places, {})

    def test_times(self):
        self.assertEqual(time_ms("40 ms"), 40)
        self.assertEqual(time_ms("1.5 s"), 1500)
        self.assertEqual(time_ms("2 days"), 172_800_000)
        self.assertEqual(time_ms("1 month"), 2_592_000_000)
        self.assertEqual(time_ms("2 years"), 2 * 365 * 86_400_000)
        with self.assertRaises(ValueError):
            time_ms("soon")


class Problems(unittest.TestCase):
    def test_every_problem_is_listed_at_once(self):
        with self.assertRaises(DrawingError) as caught:
            build({"parts": {"A B": "x", "c": {"in": "none"}}, "links": {"c > d": "", "c-d": ""}})
        self.assertEqual(len(caught.exception.problems), 4)

    def test_without_needs_a_clear_answer(self):
        data = small(
            runs={"r": {"steps": [{"on": "a > b", "say": "saves", "without": {"b": "maybe"}}]}}
        )
        with self.assertRaises(DrawingError):
            build(data)

    def test_groups_cannot_be_inside_themselves(self):
        with self.assertRaises(DrawingError):
            build(small(groups={"x": {"in": "y"}, "y": {"in": "x"}}))


class Audience(unittest.TestCase):
    def test_the_usual_reader_sits_at_a_desk(self):
        self.assertEqual(build(small()).audience, {"who": "makers", "where": "desk"})
        room = build(small(audience={"where": "room"})).audience
        self.assertEqual(room, {"who": "makers", "where": "room"})

    def test_a_strange_place_is_said(self):
        for bad in ({"where": "moon"}, {"when": "now"}, {"who": ["makers"]}):
            with self.assertRaises(DrawingError) as error:
                build(small(audience=bad))
            self.assertIn("audience", str(error.exception))

    def test_more_looks(self):
        self.assertEqual(list(build(small(looks={"sea": {}})).looks), ["sea"])
        for bad in ({"sea": "blue"}, {"a b": {}}, ["sea"]):
            with self.assertRaises(DrawingError):
                build(small(looks=bad))


class Speed(unittest.TestCase):
    def test_four_speeds_and_medium_is_the_usual_one(self):
        self.assertEqual(build(small()).speed, "medium")
        self.assertEqual(build(small(speed="fastest")).speed, "fastest")
        with self.assertRaises(DrawingError) as error:
            build(small(speed="warp"))
        self.assertIn("slow, medium, fast, faster or fastest", str(error.exception))


class Answers(unittest.TestCase):
    def test_the_data_or_a_step_says_that_something_comes_back(self):
        links = {"a > b": {"name": "asks", "answer": "yes"}, "b > c": "asks", "a > c": "tells"}
        steps = [{"on": "b > c", "say": "In."}, {"on": "b < c", "say": "Back."}]
        parts = {"a": "A", "b": "B", "c": "C"}
        drawing = build({"parts": parts, "links": links, "runs": {"r": {"steps": steps}}})
        self.assertEqual(answers(drawing), {"a > b", "b > c"})
        self.assertEqual(drawing.links["a > b"].answer, "yes")


if __name__ == "__main__":
    unittest.main()
