# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""A kind of drawing adds a table or a field with one line, and every command knows it."""

import unittest
from dataclasses import dataclass
from unittest.mock import patch

from engine.change import change, piece
from engine.check import notes, problems
from engine.compare import compare, say
from engine.compose import compose
from engine.model import DrawingError, build
from engine.more import LINK, PART, TABLES, Field, Table, unknown
from engine.redline import together
from formats.data import to_text
from tests.support import example


@dataclass
class Plan:
    name: str
    of: str


def read(id_, entry, drawing, problems_):
    if entry["of"] not in drawing.parts:
        problems_.append(f'Plan "{id_}" is about "{entry["of"]}", but that part doesn\'t exist.')
    return Plan(entry["name"], entry["of"])


def number(value, where, problems_):
    if not isinstance(value, int):
        problems_.append(f'{where}: "height" must be a number.')
    return value


PLANS = Table(
    read,
    problems=lambda drawing, plans: [f"{p.name} is empty." for p in plans.values() if p.of == "db"],
    notes=lambda drawing, plans: [f"Nobody dated {p.name}." for p in plans.values()],
    differs=lambda old, new: [f"was about {old.of}, now {new.of}"] if old.of != new.of else [],
)


def small(**more):
    data = {"title": "T", "parts": {"a": "A", "db": {"name": "DB"}}, "links": {"a > db": "x"}}
    return {**data, "look": example("shop")["look"], **more}


class OwnTable(unittest.TestCase):
    def setUp(self):
        for table, one in ((TABLES, {"plans": PLANS}), (PART, {"height": Field(number)})):
            there = patch.dict(table, one, clear=True)
            there.start()
            self.addCleanup(there.stop)
        self.data = small(plans={"move": {"name": "The move", "of": "a"}})

    def test_the_drawing_has_its_objects(self):
        self.assertEqual(build(self.data).more, {"plans": {"move": Plan("The move", "a")}})
        self.assertEqual(build(small()).more, {"plans": {}})

    def test_what_is_wrong_in_it_stops_everything(self):
        for wrong in ({"move": {"name": "x", "of": "gone"}}, ["x"]):
            with self.assertRaises(DrawingError):
                build(small(plans=wrong))

    def test_the_check_asks_it(self):
        drawing = build(self.data)
        self.assertIn("Nobody dated The move.", notes(drawing, compose(drawing)))
        drawing = build(small(plans={"p": {"name": "P", "of": "db"}}))
        self.assertIn("P is empty.", problems(drawing, compose(drawing)))

    def test_change_and_show_know_it(self):
        after, said = change(self.data, {"plans": {"move": {"of": "db"}, "b": {"name": "B"}}})
        self.assertEqual(said, ["plans: added b", "plans: changed move"])
        self.assertEqual(piece(after, "move"), {"plans": {"move": after["plans"]["move"]}})
        self.assertIn('  "plans": {\n    "move": {"name"', to_text(after))

    def test_a_table_in_an_entry_gets_a_line_for_each_row(self):
        text = to_text(small(plans={"move": {"name": "M", "of": "a", "rows": {"x": {"b": 1}}}}))
        self.assertIn('"of": "a",\n      "rows": {\n        "x": {"b": 1}\n      }\n    }', text)

    def test_compare_says_what_changed(self):
        after = small(
            plans={"move": {"name": "The move", "of": "db"}, "b": {"name": "B", "of": "a"}}
        )
        found = compare(build(self.data), build(after))
        self.assertEqual(say(found), ["New: B.", "Changed: The move: was about a, now db."])
        together(found)  # the picture has only the map

    def test_a_field_of_a_part(self):
        data = small()
        data["parts"]["db"]["height"] = 3
        self.assertEqual(build(data).parts["db"].more, {"height": 3})
        self.assertEqual(
            say(compare(build(small()), build(data))), ["Changed: DB: height was not known, now 3."]
        )
        data["parts"]["db"]["height"] = "many"
        with self.assertRaises(DrawingError):
            build(data)
        self.assertNotIn("height", LINK)


class Unknown(unittest.TestCase):
    def test_a_field_that_nothing_reads_is_named(self):
        step = {"on": "a > db", "say": "x", "tkaes": "1 s"}
        runs = {"r": {"steps": [step, {"together": [{**step}, [{**step}]], "wiat": "all"}]}}
        data = small(plan={}, runs=runs)
        data["parts"]["db"]["colour"] = "red"
        want = ["plan", "parts.db.colour", "runs.r, entry 1: tkaes"]
        self.assertEqual(unknown(data)[:3], want)
        self.assertEqual(len(unknown(data)), 6)
        drawing = build(data)
        self.assertTrue(
            any("doesn't know these fields" in n for n in notes(drawing, compose(drawing)))
        )

    def test_nothing_strange_in_our_own_drawings(self):
        for name in ("shop", "search", "new-teammate"):
            self.assertEqual(unknown(example(name)), [])


if __name__ == "__main__":
    unittest.main()
