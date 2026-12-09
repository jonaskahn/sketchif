# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import re
import unittest
import xml.etree.ElementTree as xml

from engine.compose import compose
from engine.look import full_look
from engine.model import MARKS, build
from engine.paint import paint
from engine.picture import as_copy
from formats.drawio import to_drawio
from formats.mermaid import to_mermaid
from tests.exports import FULL, cases
from tests.support import LOOK, example


def shop():
    return build(example("shop"))


class Drawio(unittest.TestCase):
    def setUp(self):
        self.drawing = shop()
        self.root = xml.fromstring(
            to_drawio(self.drawing, compose(self.drawing), full_look(LOOK))
        ).find(".//root")

    def test_every_id_is_there_once(self):
        ids = [item.get("id") for item in self.root]
        self.assertEqual(len(ids), len(set(ids)))
        for name, table in (
            ("part", self.drawing.parts),
            ("link", self.drawing.links),
            ("group", self.drawing.groups),
        ):
            for id_ in table:
                self.assertIn(f"{name}:{id_}", ids)

    def test_arrows_are_tied_to_shapes(self):
        ids = {item.get("id") for item in self.root}
        arrows = self.root.findall(".//mxCell[@edge]")
        self.assertEqual(len(arrows), len(self.drawing.links))
        for arrow in arrows:
            self.assertLessEqual({arrow.get("source"), arrow.get("target")}, ids)

    def test_the_main_run_and_the_title_are_there(self):
        labels = {item.get("id"): item.get("label") for item in self.root}
        self.assertEqual(labels["link:app > api"], "1, 5: HTTPS")
        self.assertEqual(labels["link:support > api"], "HTTPS")
        title = next(item for item in self.root if item.get("id") == "title")
        self.assertTrue(title.get("value").startswith("Online shop\n"))

    def test_an_icon_moves_with_its_shape(self):
        copy = as_copy(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"/>')
        icons = {"x": {"copy": copy}, "y": {"letters": "Yy"}}
        parts = {id_: {"name": id_, "icon": id_} for id_ in "xy"}
        drawing = build({"parts": parts, "look": {**LOOK, "icons": icons}})
        text = to_drawio(drawing, compose(drawing), full_look(drawing.look))
        cells = {cell.get("id"): cell for cell in xml.fromstring(text).iter("mxCell")}
        self.assertEqual(cells["icon:x"].get("parent"), "part:x")
        self.assertIn(f"image={copy.replace(';base64', '')};", cells["icon:x"].get("style"))
        self.assertEqual(cells["icon:y"].get("value"), "Yy")

    def test_facts_travel_with_their_source(self):
        queue = next(item for item in self.root if item.get("id") == "part:queue")
        api = next(item for item in self.root if item.get("id") == "part:api")
        self.assertEqual(queue.get("Owner"), "not known")
        self.assertEqual(api.get("Runs_on"), "3 servers (from: made up)")


class Roles(unittest.TestCase):
    def test_every_role_in_every_format(self):
        drawing = build({"parts": {role: {"name": role, "is": role} for role in MARKS}})
        sheet, look = compose(drawing), full_look(LOOK)
        marks = re.findall(r'class="mark"[^>]* d="([^"]+)"', paint(drawing, sheet, look))
        self.assertEqual(len(set(marks)), len(MARKS))
        xml.fromstring(to_drawio(drawing, sheet, look))
        shapes = re.findall(r'^  \w+([^"]+)"', to_mermaid(drawing), re.M)
        self.assertEqual(len(set(shapes)), len(MARKS))


class Waiting(unittest.TestCase):
    def test_a_dashed_arrow_in_every_format(self):
        links = {"a > b": {"name": "event", "waits": False}, "b > a": "asks"}
        drawing = build({"parts": {"a": "A", "b": "B"}, "links": links})
        sheet, look = compose(drawing), full_look(LOOK)
        svg = paint(drawing, sheet, look)
        dashed = re.findall(r'class="line"[^>]*stroke-dasharray', svg)
        self.assertEqual(len(dashed), 1)
        self.assertEqual(to_drawio(drawing, sheet, look).count("dashed=1"), 1)
        self.assertEqual(to_mermaid(drawing).count("-.->"), 1)


class Answers(unittest.TestCase):
    def test_the_way_back_is_in_every_format(self):
        links = {"a > b": {"name": "asks", "answer": "yes"}, "b > a": "tells"}
        drawing = build({"parts": {"a": "A", "b": "B"}, "links": links})
        text = to_drawio(drawing, compose(drawing), full_look(LOOK))
        self.assertEqual((text.count("startArrow=block"), text.count("startArrow=none")), (1, 1))
        self.assertEqual(to_mermaid(drawing).count("<-->"), 1)


class Mermaid(unittest.TestCase):
    def test_every_part_and_arrow(self):
        drawing = shop()
        text = to_mermaid(drawing)
        self.assertEqual(text.count("-->") + text.count("-.->"), len(drawing.links))
        for part in drawing.parts.values():
            self.assertIn(part.name, text)

    def test_quotes_cannot_break_out(self):
        text = to_mermaid(build({"parts": {"a": 'Say "hi" #1 <b>'}}))
        self.assertIn("Say #quot;hi#quot; #35;1 #lt;b#gt;", text)

    def test_a_new_part_changes_no_other_line(self):
        data = example("shop")
        before = to_mermaid(build(data), full_look(LOOK)).splitlines()
        data["parts"] = {"early": "New", **data["parts"]}
        after = to_mermaid(build(data), full_look(LOOK)).splitlines()
        self.assertEqual([line for line in after if "early" not in line], before)

    def test_ids_that_mermaid_would_read_as_its_own_words(self):
        parts = dict.fromkeys(("end", "end-user", "style-guide", "the_end", "a--b", "ending", "x-"))
        parts = {id_: id_ for id_ in parts} | {"api": {"name": "API", "in": "api"}}
        text = to_mermaid(build({"parts": parts, "groups": {"api": "APIs"}}))
        found = re.findall(r"^\s*(?:subgraph )?([\w-]+)\[", text, re.M)
        self.assertEqual(
            found,
            ["the_end", "the_end-user", "the_style-guide", "the_end_", "a_-b", "ending", "x_"]
            + ["api_", "api"],
        )

    def test_the_numbers_and_the_signs_are_there(self):
        text = to_mermaid(build(FULL))
        for words in ("6,444", "5,000 Too far away", "one cause is enough", "or, 40 %", "Hà Nội"):
            self.assertIn(words, text)
        self.assertIn('|"1: a #quot;b#quot;'.replace("1:", "2a, 3:"), text)
        self.assertNotIn("Empty", text)  # a frame around nothing


class NoDefaults(unittest.TestCase):
    """A file for another tool has only colours of its look, and says all of them itself."""

    def test_mermaid(self):
        for drawing, look, *_ in cases():
            text, own = to_mermaid(drawing, look), set(look["day"].values())
            self.assertLessEqual(set(re.findall(r"(?<!&)#[0-9A-Fa-f]{6}", text)), own)
            boxes = re.findall(r"^  style \S+ fill:(\S+?),color:(\S+?),stroke:", text, re.M)
            self.assertGreaterEqual(len(boxes), len(drawing.parts))
            self.assertIn("theme: base", text)
            self.assertIn("curve: linear", text)


if __name__ == "__main__":
    unittest.main()
