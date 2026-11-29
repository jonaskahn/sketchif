# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Trees and counts: numbers that add up, causes, questions, and who owns what."""

import re
import tempfile
import unittest
from pathlib import Path

from engine.check import notes, problems
from engine.compare import compare, say
from engine.compose import compose
from engine.look import full_look
from engine.model import DrawingError, build
from engine.paint import paint
from engine.sources import FOUND, look_up
from tests.support import LOOK


def made(parts, links, **more):
    """A drawing from short forms. A name alone is enough for a part."""
    return build({"title": "T", "look": LOOK, "parts": parts, "links": links, **more})


def wrong(drawing):
    return problems(drawing, compose(drawing))


def said(drawing):
    return "\n".join(notes(drawing, compose(drawing)))


# The numbers of a published PRISMA 2020 drawing: ILCOR, CoSTR, "Figure 1 PRISMA diagram",
# https://costr.ilcor.org/assets/images/photos/Figure-1-PRISMA-diagram.pdf, read on 31 December
# 2026. The last box there has 15 studies and 2 systematic reviews, so 17 reports in all.
REVIEW = {
    "parts": {
        "found": {"name": "Records found", "count": 6444},
        "twins": {"name": "Taken out before", "count": 1920},
        "screened": {"name": "Records read", "count": 4524},
        "off": {"name": "Records left out", "count": 4472},
        "sought": {"name": "Reports asked for", "count": 52},
        "missing": {"name": "Reports not found", "count": 0},
        "read": {"name": "Reports read", "count": 52},
        "out": {"name": "Reports left out"},
        "in": {"name": "In the review", "count": 17},
    },
    "links": {
        "found > screened": {},
        "found > twins": {"why": {"The same record twice": 1920}},
        "screened > sought": {},
        "screened > off": {"why": []},
        "sought > read": {},
        "sought > missing": {"why": []},
        "read > in": {},
        "read > out": {
            "count": [35, "figure 1"],
            "why": {
                "Wrong people": 3,
                "Wrong treatment": 8,
                "Wrong comparison": 6,
                "Wrong kind of study": 7,
                "A comment": 2,
                "Only a short text of a talk": 9,
            },
        },
    },
}


class Counts(unittest.TestCase):
    def test_a_published_review_adds_up(self):
        drawing = made(**REVIEW)
        self.assertEqual(wrong(drawing), [])
        self.assertEqual(drawing.parts["out"].tally.number, 35)
        self.assertIn("Nobody said why they left: Records left out.", said(drawing))

    def test_every_wrong_number_is_found(self):
        def after(part, count):
            parts = {**REVIEW["parts"], part: {**REVIEW["parts"][part], "count": count}}
            return wrong(made(parts, REVIEW["links"]))

        self.assertEqual(
            after("screened", 4520),
            [
                "Records found has 6,444, but only 6,440 go on. 4 are missing.",
                "Records read has 4,520, but 4,524 go on. That is 4 too many.",
            ],
        )
        self.assertEqual(
            after("in", 15), ["Reports read has 52, but only 50 go on. 2 are missing."]
        )
        links = {**REVIEW["links"], "found > twins": {"why": {"The same record twice": 1900}}}
        self.assertEqual(
            wrong(made(REVIEW["parts"], links)),
            ["The reasons of Taken out before add up to 1,900, but 1,920 left."],
        )

    def test_two_ways_into_one_box(self):
        parts = {"mail": "By mail", "phone": "By phone", "all": {"name": "All", "count": 30}}
        good = made(parts, {"mail > all": {"count": 12}, "phone > all": {"name": "x", "count": 18}})
        self.assertEqual(wrong(good), [])
        self.assertEqual([link.words for link in good.links.values()], ["12", "x, 18"])
        bad = made(parts, {"mail > all": {"count": 12}, "phone > all": {"count": 17}})
        self.assertEqual(wrong(bad), ["All has 30, but only 29 come in. 1 is missing."])
        both = made({**parts, "all": "All"}, {"mail > all": {"count": 1}, "phone > all": "x"})
        self.assertIsNone(both.parts["all"].tally)

    def test_a_gap_is_said_and_never_filled(self):
        drawing = made(
            {"a": {"name": "Start", "count": [9, "p. 1"]}, "b": "Rest", "c": {"name": "Left"}},
            {"a > b": {"count": []}, "a > c": {"count": [4, "p. 1"], "why": {"No": 3, "Ill": []}}},
        )
        self.assertEqual(wrong(drawing), [])
        self.assertIsNone(drawing.parts["b"].tally.number)
        self.assertIn("Not known: a > b: How many; a > c: How many, Ill.", said(drawing))
        # What is known already is too much, whatever the gap is.
        more = made(
            {"a": {"name": "Start", "count": 9}, "b": "Rest", "c": "Left"},
            {"a > b": {"count": []}, "a > c": {"count": 10}},
        )
        self.assertEqual(wrong(more), ["Start has 9, but 10 go on. That is 1 too many."])

    def test_a_number_is_looked_up_like_a_fact(self):
        drawing = made({"a": {"name": "A", "count": [6444, "report.md"]}}, {})
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "report.md").write_text("We found 6,444 records.\n", "utf-8")
            self.assertEqual([one.result for one in look_up(drawing, Path(folder))], [FOUND])

    def test_what_nobody_can_read_stops(self):
        for field, value in (("count", "many"), ("count", -1), ("count", True), ("count", 1.5)):
            with self.assertRaises(DrawingError):
                made({"a": {"name": "A", field: value}}, {})
        for field, value in (("why", "tired"), ("why", {"x": "y"}), ("share", "half")):
            with self.assertRaises(DrawingError):
                made({"a": "A", "b": "B"}, {"a > b": {field: value}})

    def test_a_comparison_says_the_new_number(self):
        before = made({"a": "A", "b": "B"}, {"a > b": {"count": 9, "why": {"No": 9}}})
        after = made({"a": "A", "b": "B"}, {"a > b": {"count": 1200, "why": []}})
        self.assertEqual(
            say(compare(before, after)),
            ["Changed: A to B: count was 9, now 1,200; why was No 9, now not known."],
        )


class OnTheBox(unittest.TestCase):
    def drawn(self, **look):
        drawing = made(**REVIEW)
        sheet = compose(drawing)
        return sheet, paint(drawing, sheet, full_look({**LOOK, **look}))

    def test_the_numbers_end_in_one_line_and_the_reasons_stand_below(self):
        sheet, svg = self.drawn()
        ends = set(re.findall(r'<text x="([\d.]+)"[^>]*text-anchor="end"[^>]*>([\d,]+)<', svg))
        self.assertIn((f"{sheet.boxes['found'].right - 16}", "6,444"), ends)
        self.assertIn(">Wrong kind of study<", svg)
        self.assertIn(">Reasons not known<", svg)
        self.assertNotIn(">6,444<", re.sub(r'<g class="parts">.*', "", svg))

    def test_a_look_without_icons_has_room_too(self):
        svg = self.drawn(side="none")[1]
        self.assertIn('class="reasons" transform="translate(-40 0)"', svg)


class Shares(unittest.TestCase):
    PARTS = {"a": "Ada", "b": "Ben", "c": "Shop"}

    def test_more_than_everything_is_wrong(self):
        drawing = made(self.PARTS, {"a > c": {"share": "60 %"}, "b > c": {"share": 45}})
        self.assertEqual(wrong(drawing), ["The shares of Shop add up to 105 %."])
        self.assertEqual(drawing.links["a > c"].words, "60 %")

    def test_the_rest_is_not_known(self):
        drawing = made(self.PARTS, {"a > c": {"share": ["60 %", "register"]}, "b > c": "sells"})
        self.assertEqual(wrong(drawing), [])
        self.assertIn("Shop: 40 % not known.", said(drawing))

    def test_rounded_shares_are_whole(self):
        links = {f"{one} > c": {"share": "33.3 %"} for one in "abd"}
        drawing = made({**self.PARTS, "d": "Dora"}, links)
        self.assertNotIn("% not known", said(drawing))


if __name__ == "__main__":
    unittest.main()
