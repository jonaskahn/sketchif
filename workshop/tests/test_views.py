# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A new view needs one line, and its data can stand in a table of its own."""

import re
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from engine.compose import compose
from engine.model import build
from engine.more import TABLES, Table
from engine.nest import levels
from engine.steps import paint_steps
from engine.views import VIEWS, View, several, things, views_of
from engine.words import WORDS, say
from formats.page import to_page
from tests.support import LOOK, ROOT, example


def read(id_, entry, drawing, problems):
    return SimpleNamespace(name=entry["name"])


def paint(drawing, plan, look, colours=None, id_="plan"):
    run = next(iter(drawing.runs.values()))
    return paint_steps(drawing, run, look, colours, id_).replace(
        "<title", f"<!--{plan.name}--><title"
    )


def page(data):
    drawing = build({**data, "look": LOOK})
    sheets = [compose(one) for one in levels(drawing)]
    return to_page(drawing, sheets[0], sheets[1:])


class Runs(unittest.TestCase):
    def test_every_view_has_a_sign_a_name_and_traits(self):
        assets = ROOT / "skills" / "sketchif" / "assets"
        views, buttons = ((assets / f"{n}.js").read_text("utf-8") for n in ("views", "buttons"))
        for view in VIEWS:
            self.assertIn(f"view_{view}", WORDS)
            self.assertIn(f'add("{view}", {{', views)
            self.assertRegex(buttons, rf"(?m)^    {view}: ")

    def test_a_drawing_without_runs_has_only_its_map(self):
        self.assertEqual(views_of(build({"title": "T", "parts": {"a": "A"}})), [])

    def test_the_button_is_there_when_only_a_smaller_drawing_has_the_view(self):
        run = {"in": {"name": "In", "steps": [{"on": "x", "say": "It works."}]}}
        parts = {"a": {"name": "A", "inside": "small"}}
        data = {
            "title": "T",
            "parts": parts,
            "inner": {"small": {"parts": {"x": "X"}, "runs": run}},
        }
        self.assertEqual(views_of(build(data)), ["steps", "lanes"])


class OwnTable(unittest.TestCase):
    def setUp(self):
        for table, one in (
            (TABLES, {"plans": Table(read)}),
            (VIEWS, {"plan": View(paint, "plans")}),
            (WORDS, {"view_plan": "Plan"}),
        ):
            there = patch.dict(table, one)
            there.start()
            self.addCleanup(there.stop)
        self.shop = example("shop")

    def test_one_entry_needs_no_choice(self):
        text = page({**self.shop, "edit": False, "plans": {"move": {"name": "The <move>"}}})
        self.assertIn(
            f'data-view="plan" data-icon="plan" aria-pressed="false">{say("view_plan")}<', text
        )
        self.assertIn(
            'data-view="plan" data-item="move" data-name="The &lt;move&gt;" hidden>', text
        )
        self.assertNotIn('<select id="items">', text)

    def test_two_entries_can_be_chosen(self):
        data = {**self.shop, "plans": {"a": {"name": "A"}, "b": {"name": "B"}}}
        self.assertTrue(several(build(data)))
        self.assertEqual(list(things(build(data), "plan")), ["a", "b"])
        text = page(data)
        self.assertIn('<select id="items"></select>', text)
        self.assertEqual(re.findall(r'data-item="(\w)"', text), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
