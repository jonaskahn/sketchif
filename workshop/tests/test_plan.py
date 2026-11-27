# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A plan has real dates, says what can't be true, and stays easy to read whatever is in it."""

import tempfile
import unittest
from datetime import date
from pathlib import Path

from engine.check import notes, problems
from engine.compare import compare, say
from engine.compose import compose
from engine.model import DrawingError, build
from engine.plan import chain, later, placed, room
from engine.sources import look_up
from formats.data import to_text
from tests.support import LOOK, drawing, example


def with_rows(rows, **more):
    data = {"title": "T", "parts": {"a": "Team", "b": "System"}, "groups": {"g": "Office"}}
    return build({**data, "look": LOOK, "plans": {"p": {"name": "P", "rows": rows}}, **more})


def plan_of(rows):
    return with_rows(rows).more["plans"]["p"]


def dates(plan, *late):
    return {id_: (str(one.start), str(one.last)) for id_, one in placed(plan, *late).items()}


class Calendar(unittest.TestCase):
    def test_months_follow_the_calendar_and_days_are_exact(self):
        for start, takes, end in (
            ("2027-01-31", (1, "month"), "2027-02-28"),
            ("2028-01-31", (1, "month"), "2028-02-29"),
            ("2028-02-29", (1, "year"), "2029-02-28"),
            ("2028-02-29", (4, "year"), "2032-02-29"),
            ("2027-12-31", (2, "month"), "2028-02-29"),
            ("2027-10-31", (1, "month"), "2027-11-30"),
            ("2028-02-28", (2, "day"), "2028-03-01"),
            ("2027-01-04", (6, "week"), "2027-02-15"),
        ):
            self.assertEqual(str(later(date.fromisoformat(start), takes)), end)

    def test_the_end_is_the_last_day_and_the_next_one_starts_the_day_after(self):
        plan = plan_of(
            {
                "a": {"from": "2027-01-31", "takes": "1 month"},
                "b": {"after": ["a"], "takes": "1 day"},
                "c": {"after": ["b"], "takes": "0 days"},
            }
        )
        self.assertEqual(
            dates(plan),
            {
                "a": ("2027-01-31", "2027-02-27"),
                "b": ("2027-02-28", "2027-02-28"),
                "c": ("2027-02-28", "2027-02-28"),
            },
        )

    def test_a_point_that_begins_something_is_on_the_day_after(self):
        rows = {
            "a": {"from": "2027-05-01", "takes": "3 days"},
            "open": {"after": ["a"], "on": "2027-05-04"},
            "b": {"after": ["open"], "takes": "2 days"},
        }
        plan = plan_of(rows)
        self.assertEqual(dates(plan)["b"], ("2027-05-04", "2027-05-05"))
        moved = dates(plan, ("a", (1, "day")))
        self.assertEqual(moved["open"][0], "2027-05-04", "The last day of the work is early enough")
        self.assertEqual(moved["b"][0], "2027-05-05")
        self.assertEqual(dates(plan, ("a", (2, "day")))["open"][0], "2027-05-06")

    def test_a_plan_of_two_years(self):
        plan = build(drawing("library")).more["plans"]["move"]
        found = dates(plan)
        self.assertEqual(found["needs"], ("2027-01-04", "2027-03-14"))
        self.assertEqual(found["pilot"], ("2028-02-26", "2028-04-21"), "2028 is a leap year.")
        self.assertEqual(found["live"][0], "2028-08-07")
        rows, pairs = chain(plan)
        self.assertEqual(set(plan.rows) - rows, {"clean", "network", "train"})
        self.assertIn(("fix", "live"), pairs)
        self.assertEqual(room(plan, "end"), 0)

    def test_the_longest_chain_has_the_least_room(self):
        """The fresh food stands fixed right before the opening, but the tents have less room."""
        plan = plan_of(
            {
                "tents": {"from": "2027-05-10", "takes": "16 days"},
                "food": {"from": "2027-05-10", "takes": "5 days"},
                "fresh": {"after": ["food"], "from": "2027-05-27", "takes": "1 day"},
                "open": {"after": ["tents", "fresh"], "on": "2027-05-28"},
            }
        )
        self.assertEqual(chain(plan)[0], {"tents", "open"})


class Findings(unittest.TestCase):
    def refused(self, rows, **more):
        with self.assertRaises(DrawingError) as caught:
            with_rows(rows, **more)
        return "\n".join(caught.exception.problems)

    def told(self, rows, look, **more):
        full = with_rows(rows, **more)
        return "\n".join(look(full, compose(full)))

    def test_what_can_not_be_read(self):
        start = {"from": "2027-01-04", "takes": "1 week"}
        for rows, words in (
            ({"a": {"from": "2027-02-29"}}, "isn't a day in the calendar"),
            ({"a": {"from": "20270104"}}, "isn't a day in the calendar"),
            ({"a": {"on": "0027-01-04"}}, "isn't a day in the calendar"),
            ({"a": {**start, "by": "x"}}, "no such part or group"),
            ({"a": {**start, "part": "g"}}, "that part doesn't exist"),
            ({"a": {**start, "after": ["x"]}}, "no such row"),
            ({"a": {**start, "after": "x"}}, "must be a list"),
            ({"a": {**start, "takes": "2 h"}}, "whole days, weeks, months"),
            ({"a": {**start, "takes": "1.5 months"}}, "whole days, weeks, months"),
            ({"a": {**start, "takes": "900 years"}}, "whole days, weeks, months"),
            ({"a": {**start, "on": "2027-01-04"}}, '"from" and "on"'),
            ({"a": {"on": "2027-01-04", "takes": "1 day"}}, '"on" and "takes"'),
            ({"a": {"takes": "1 day"}}, "has no date"),
            ({"A b": start}, "may only use"),
            ({"a": 3}, "must be a name or an object"),
            ({}, 'needs "rows"'),
        ):
            self.assertIn(words, self.refused(rows))
        rows = {
            f"r{n}": {"after": [f"r{n - 1}"] if n else [], "takes": "90 years"} for n in range(99)
        }
        rows["r0"]["from"] = "2027-01-01"
        self.assertIn("longer than 100 years", self.refused(rows))

    def test_a_circle_is_named(self):
        rows = {
            "a": {"from": "2027-01-04", "takes": "1 day"},
            "b": {"after": ["a", "d"], "takes": "1 day"},
            "c": {"after": ["b"], "takes": "1 day"},
            "d": {"after": ["c"], "takes": "1 day"},
        }
        self.assertIn("goes in a circle: b > c > d > b.", self.refused(rows))

    def test_a_date_that_can_not_be_met(self):
        rows = {
            "a": {"name": "Build", "from": "2027-01-04", "takes": "1 week"},
            "b": {"name": "Test", "after": ["a"], "from": "2027-01-10", "takes": "1 day"},
            "c": {"name": "Open", "after": ["a"], "on": "2027-01-09"},
            "d": {"name": "Pay", "after": ["a"], "on": "2027-01-10"},
        }
        said = self.told(rows, problems)
        self.assertIn("P: Test starts on 10 Jan 2027, before Build ends on 10 Jan 2027.", said)
        self.assertIn("P: Open can't be on 9 Jan 2027: Build ends on 10 Jan 2027.", said)
        self.assertNotIn("Pay", said, "A point can be on the last day of the work.")

    def test_what_nobody_knows_is_a_note(self):
        rows = {
            "a": {"name": "Ask", "from": "2027-01-04", "colour": "red"},
            "b": {"name": "Then", "after": ["a"], "takes": "1 week", "by": "a"},
            "c": {"name": "Alone", "from": ["2027-01-04", "you said"], "takes": "1 week"},
            "d": "Only a name",
        }
        said = self.told(rows, notes)
        for line in (
            "do nothing: plans.p.a.colour.",
            "how long this takes: Ask; Only a name.",
            "No place in time yet: Then; Only a name.",
            "No source for the date: Ask.",
            "nothing waits for it: Alone; Only a name.",
            "who does it: Ask; Alone; Only a name.",
            "No source for the lengths",
        ):
            self.assertIn(line, said)
        self.assertEqual(self.told(rows, problems), "")
        self.assertNotIn("the lengths", self.told(rows, notes, times="you said"))

    def test_a_drawing_with_a_good_plan_has_no_notes_about_it(self):
        full = build(drawing("library"))
        self.assertEqual(problems(full, compose(full)), [])
        self.assertFalse([line for line in notes(full, compose(full)) if line.startswith("Move")])


class Everywhere(unittest.TestCase):
    def test_old_drawings_have_no_plan(self):
        full = build(example("shop"))
        self.assertEqual(full.more["plans"], {})

    def test_compare_names_the_days(self):
        old, new = drawing("library"), drawing("library")
        rows = new["plans"]["move"]["rows"]
        rows["train"]["takes"] = "9 months"
        rows["fix"]["by"] = "it"
        del rows["clean"]
        rows["import"]["after"] = ["build"]
        said = "\n".join(say(compare(build(old), build(new))))
        for words in (
            "Train the desk staff was 26 Feb to 25 May 2028, now 26 Feb to 25 Nov 2028",
            "Clean the reader records is gone",
            "Repair what the trial found has other details now",
            "the end was 31 Dec 2028, now 25 Feb 2029",
        ):
            self.assertIn(words, said)
        self.assertEqual(say(compare(build(old), build(old))), ["Nothing changed."])

    def test_a_date_is_looked_up_like_every_fact(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "plan.md").write_text("Start: 2027-01-04\n", encoding="utf-8")
            rows = {"a": {"name": "Go", "from": ["2027-01-04", "plan.md:1"], "takes": "1 day"}}
            [proof] = look_up(with_rows(rows), Path(folder))
        self.assertEqual((proof.where, proof.fact, proof.line), ("P, Go", "from", 1))

    def test_each_row_has_a_line_in_the_file(self):
        self.assertIn(
            '\n        "train": {"name": "Train the desk staff"', to_text(drawing("library"))
        )


if __name__ == "__main__":
    unittest.main()
