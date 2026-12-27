# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A plan has real dates, says what can't be true, and stays easy to read whatever is in it."""

import io
import json
import os
import random
import re
import tempfile
import unittest
import xml.etree.ElementTree as xml
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path

import sketchif
from engine import paint_plan as painted
from engine.check import notes, problems
from engine.compare import compare, say
from engine.compose import compose
from engine.look import full_look
from engine.model import DrawingError, build
from engine.nest import standing_alone
from engine.plan import FIELDS, chain, late_words, later, placed, room
from engine.sources import look_up
from engine.text import width
from formats.data import to_text
from formats.page import to_page
from tests.support import LOOK, ROOT, drawing, example

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:24").split(":"))
UNITS = ("days", "weeks", "months")
NAMES = (
    "Ask",
    "Choose the place",
    "Write down what every branch needs before anybody buys something",
    "Donaudampfschifffahrtsgesellschaftskapitänsmütze",
    "お客様が新しいシステムを使い始める前に確認する",
    "Build",
)


def with_rows(rows, **more):
    data = {"title": "T", "parts": {"a": "Team", "b": "System"}, "groups": {"g": "Office"}}
    return build({**data, "look": LOOK, "plans": {"p": {"name": "P", "rows": rows}}, **more})


def plan_of(rows):
    return with_rows(rows).more["plans"]["p"]


def dates(plan, *late):
    return {id_: (str(one.start), str(one.last)) for id_, one in placed(plan, *late).items()}


def random_plan(seed):
    """Up to 30 rows with random links, lengths, dates of their own and gaps in what is known."""
    pick, rows = random.Random(seed), {}
    begin = date(2027, 1, 1) + timedelta(days=pick.randrange(700))
    unit = pick.choice(UNITS)
    for n in range(pick.randint(2, 30)):
        row = {"name": f"{pick.choice(NAMES)} {n}"}
        before = pick.sample(range(max(0, n - 6), n), min(n, pick.choice((0, 1, 1, 1, 2, 3))))
        if before:
            row["after"] = [f"r{one}" for one in before]
        day = str(begin + timedelta(days=pick.randrange(200)))
        kind = pick.random()
        if kind < 0.12:
            row["on"] = day
        elif kind > 0.03 or not n:
            row["takes"] = f"{pick.choice((0, 1, 2, 3, 5, 9))} {unit}"
        if not before or (kind > 0.8 and "on" not in row):
            row.setdefault("on" if "on" in row else "from", day)
        if pick.random() < 0.7:
            row["by"] = pick.choice("ab")
        rows[f"r{n}"] = row
    return rows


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


class Late(unittest.TestCase):
    def test_what_moves_and_what_stays(self):
        plan = build(drawing("library")).more["plans"]["move"]
        said = late_words(plan, "build", (1, "month"))
        self.assertEqual(
            said[:2],
            [
                "Build and adapt the system ends on 14 Feb 2028, not on 14 Jan 2028.",
                "Trial import of loans and readers: 15 Feb to 27 Mar 2028. "
                "It was 15 Jan to 25 Feb 2028.",
            ],
        )
        self.assertEqual(len(said), 6)
        days = room(plan, "build")
        self.assertIn(
            f"stays on 31 Dec 2028. Build and adapt the system can be {days} days", said[-1]
        )
        self.assertIn("The end stays", late_words(plan, "build", (days, "day"))[-1])
        self.assertIn("The end moves", late_words(plan, "build", (days + 1, "day"))[-1])
        far = late_words(plan, "build", (5, "month"))
        self.assertIn("All branches switch over can't be on 7 Aug 2028 any more.", far)
        self.assertIn('The end of "Move', late_words(plan, "build", (5, "month"), True)[-1])

    def test_nobody_knows_the_end_when_a_length_is_missing(self):
        rows = {
            "permit": {"name": "Permit", "from": "2027-05-03", "takes": "5 months"},
            "paint": {"name": "Paint", "after": ["permit"]},
            "move": {"name": "Move in", "after": ["paint"], "takes": "0 days"},
            "end": {"name": "Contract ends", "on": "2028-06-30"},
        }
        plan = with_rows(rows).more["plans"]["p"]
        said = late_words(plan, "permit", (2, "month"))[-1]
        self.assertEqual(
            said, "Nobody said how long Paint takes, so nobody knows if the end moves."
        )
        far = late_words(plan, "permit", (2, "year"))[-1]
        self.assertEqual(far, "The end moves to 3 Oct 2029. It was 30 Jun 2028.")

    def run_command(self, data, *words):
        out, wrong = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "d.json"
            path.write_text(to_text(data), encoding="utf-8")
            with redirect_stdout(out), redirect_stderr(wrong):
                answer = sketchif.main(["late", str(path), *words])
        return answer, out.getvalue(), wrong.getvalue()

    def test_the_command(self):
        data = drawing("library")
        answer, out, _ = self.run_command(data, "train", "2 weeks")
        self.assertEqual((answer, out.count("\n")), (0, 2))
        for row, time, words in (
            ("nope", "1 week", "The rows are: needs"),
            ("train", "soon", "isn't a time of a plan"),
            ("train", "0 days", "isn't a time of a plan"),
        ):
            answer, _, wrong = self.run_command(data, row, time)
            self.assertEqual(answer, 1)
            self.assertIn(words, wrong)
        data["plans"]["two"] = data["plans"]["move"]
        self.assertIn("move/train, two/train", self.run_command(data, "train", "1 day")[2])
        self.assertIn('The end of "Move', self.run_command(data, "two/train", "1 day")[1])
        data["plans"]["two"] = {"rows": {"x": {"from": "2027-01-01"}}}
        self.assertIn("Nobody knows yet", self.run_command(data, "x", "1 day")[2])

    def test_a_plan_in_a_smaller_drawing(self):
        inner = {"parts": {"x": "X"}, "plans": drawing("library")["plans"]}
        for row in inner["plans"]["move"]["rows"].values():
            row.pop("by", None), row.pop("part", None)
        parts = {"a": {"name": "A", "inside": "small"}, "b": {"name": "B", "inside": "small"}}
        data = {"title": "T", "parts": parts, "inner": {"small": inner}, "look": LOOK}
        for row in ("train", "a/move/train"):
            self.assertEqual(self.run_command(data, row, "1 day")[0], 0)
        self.assertIn("move", standing_alone(build(data), "a").more["plans"])


class Picture(unittest.TestCase):
    def test_no_bar_and_no_word_is_in_the_way(self):
        for seed in range(FIRST, LAST):
            with self.subTest(seed=seed):
                self.calm(with_rows(random_plan(seed), times="you said"))

    def calm(self, full):
        plan, look = full.more["plans"]["p"], full_look(LOOK)
        svg = painted.paint_plan(full, plan, look)
        xml.fromstring(svg)
        words = painted._words(full, plan, False)
        self.assertEqual(list(sorted(words["order"])), sorted(plan.rows))
        for id_, row in plan.rows.items():
            lines, who = words["rows"][id_]
            self.assertEqual("".join(lines).replace(" ", ""), row.name.replace(" ", ""))
            for line, size in (
                *((one, painted.NAME) for one in lines),
                *((w, painted.WHO) for w in who),
            ):
                self.assertLessEqual(width(line, size), painted.NAMES - painted.PAD)
        for late in (None, (words["order"][0], (3, "week"))):
            self.free(plan, words, late)

    def free(self, plan, words, late):
        old, where = placed(plan), placed(plan, late)
        if late and late[0] not in where:
            return
        first, _, scale = painted._axis(old)
        y, tops, spots = 60, {}, {}
        for id_ in words["order"]:
            tops[id_] = y, 60
            if id_ in where:
                spots[id_] = painted.spot(plan.rows[id_], where[id_], first, scale, y + 30)
            y += 60
        rows = [id_ for id_ in words["order"] if id_ in spots]
        ways = painted.arrows(rows, tops, spots, plan)
        known = [(a, id_) for id_ in rows for a in plan.rows[id_].after]
        self.assertEqual(set(ways), set(known))
        for ends, way in ways.items():
            self.assertGreater(min(x for x, _ in way), painted.ENDS + 8, "Never near the words.")
            for (x1, y1), (x2, y2) in pairwise(way):
                self.assertTrue(x1 == x2 or y1 == y2)
                for id_, one in spots.items():
                    if id_ in ends:
                        continue
                    aside = max(x1, x2) <= one["left"] or min(x1, x2) >= one["right"]
                    above = max(y1, y2) <= one["y"] - painted.BAR
                    below = min(y1, y2) >= one["y"] + painted.BAR
                    self.assertTrue(aside or above or below, f"{ends} goes through {id_}")

    def test_the_axis_fits_the_length(self):
        for takes, marks, big in (
            ("18 days", 18, "Jan 2027"),
            ("10 weeks", 10, "Mar 2027"),
            ("8 months", 9, "2027"),
            ("2 years", 9, "2028"),
            ("9 years", 10, None),
            ("60 years", 7, None),
        ):
            full = with_rows({"a": {"from": "2027-01-04", "takes": takes}})
            svg = painted.paint_plan(full, full.more["plans"]["p"], full_look(LOOK))
            heads = re.search(r'<g class="heads".*?(?:<g class="closer"|</g>)', svg)[0]
            labels = re.findall(r'font-weight="400"[^>]*>([^<]+)<', heads)[2:]
            self.assertEqual(len(labels), marks, (takes, labels))
            self.assertEqual(big is None or f">{big}<" in heads, True, takes)

    def test_every_part_of_the_picture_is_in_its_frame(self):
        full = build(drawing("library"))
        svg = painted.paint_plan(full, full.more["plans"]["move"], full_look(LOOK))
        x, y, w, h = map(float, re.search(r'viewBox="([^"]+)"', svg)[1].split())
        for left, top in re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)"', svg):
            self.assertTrue(x < float(left) < x + w and y < float(top) < y + h)
        self.assertIn("The times come from: the project plan of March.", svg)


class Everywhere(unittest.TestCase):
    def test_the_page_has_a_sheet_for_each_plan(self):
        data = {**drawing("library"), "look": LOOK}
        data["plans"]["two"] = {"name": "<Two>", "rows": {"x": {"on": "2027-01-01"}}}
        full = build(data)
        page = to_page(full, compose(full))
        self.assertIn('data-view="plan" data-item="two" data-name="&lt;Two&gt;" hidden>', page)
        self.assertIn('<select id="items">', page)

    def test_old_drawings_have_no_plan(self):
        full = build({**example("shop"), "edit": False})
        self.assertEqual(full.more["plans"], {})
        self.assertNotIn('data-view="plan"', to_page(full, compose(full)))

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

    def test_the_guide_has_a_plan_that_works_and_names_every_field(self):
        text = (ROOT / "skills/sketchif/references/plan.md").read_text("utf-8")
        plans = json.loads(f"{{{re.search(r'```json(.*?)```', text, re.S)[1]}}}")["plans"]
        parts = {"team": "Team", "maker": "Maker", "shop": "Shop"}
        full = build({"title": "T", "parts": parts, "plans": plans, "look": LOOK})
        self.assertEqual(problems(full, compose(full)), [])
        for name in FIELDS:
            self.assertIn(f"\n| `{name}` |", text)

    def test_each_row_has_a_line_in_the_file(self):
        self.assertIn(
            '\n        "train": {"name": "Train the desk staff"', to_text(drawing("library"))
        )


if __name__ == "__main__":
    unittest.main()
