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

    def test_a_value_of_the_wrong_kind_is_one_clear_line(self):
        steps = {"steps": [{"on": "a", "say": "It works.", "without": 5}]}
        for more, said in (
            ({"runs": {"day": {"steps": 5}}}, '"steps" must be a list'),
            ({"runs": {"day": steps}}, '"without" must be an object'),
            ({"groups": {"g": {"in": ["x"]}}}, '"in" must be a text'),
            ({"plans": 5}, '"plans" must be an object'),
            ({"plans": {"p": {"rows": {"x": {"by": []}}}}}, '"by" must be a text'),
            ({"plans": {"p": {"rows": {"x": {"after": [["y"]]}}}}}, '"after" is a list of rows'),
            ({"title": "half a sign \ud800"}, "a sign that a file can't keep"),
        ):
            with self.assertRaises(DrawingError) as error:
                build(small(**more))
            (line,) = error.exception.problems
            self.assertIn(said, line)

    def test_ids_keep_their_order_on_the_page(self):
        step = {"steps": [{"on": "a", "say": "It works."}]}
        with self.assertRaisesRegex(DrawingError, "change their order"):
            build(small(runs={"2": step, "1": step}))
        with self.assertRaisesRegex(DrawingError, "change their order"):
            build(small(runs={"main": step, "7": step}))
        build(small(runs={"1": step, "2": step, "last": step}))

    def test_a_number_in_place_of_a_name_becomes_a_text(self):
        data = small(title=2027)
        data["parts"]["a"] = {"name": 2027}
        build(data)
        self.assertEqual((data["title"], data["parts"]["a"]["name"]), ("2027", "2027"))

    def test_an_id_cannot_end_a_piece_of_the_page(self):
        bad = '"><img src=x>'
        steps = [{"on": "a", "say": "It works."}]
        for more in (
            {"groups": {bad: "G"}},
            {"runs": {bad: {"steps": steps}}},
            {"runs": {"day": {"steps": steps}}, "processes": {bad: {"runs": ["day"]}}},
        ):
            with self.assertRaisesRegex(DrawingError, "may not hold quotes"):
                build(small(**more))
        build(small(runs={"a day, v1.2": {"steps": steps}}))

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
