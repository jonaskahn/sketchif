# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import json
import sys
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "skills" / "sketchif" / "scripts"))

from engine.compose import compose
from engine.look import full_look
from engine.model import build
from formats.drawio import to_drawio
from formats.mermaid import to_mermaid


def shop():
    return build(json.loads((ROOT / "examples" / "shop.json").read_text()))


class Drawio(unittest.TestCase):
    def setUp(self):
        self.drawing = shop()
        self.root = xml.fromstring(to_drawio(self.drawing, compose(self.drawing), full_look({}))).find(".//root")

    def test_every_id_is_there_once(self):
        ids = [item.get("id") for item in self.root]
        self.assertEqual(len(ids), len(set(ids)))
        for name, table in (("part", self.drawing.parts), ("link", self.drawing.links), ("group", self.drawing.groups)):
            for id_ in table:
                self.assertIn(f"{name}:{id_}", ids)

    def test_arrows_are_tied_to_shapes(self):
        ids = {item.get("id") for item in self.root}
        arrows = self.root.findall(".//mxCell[@edge]")
        self.assertEqual(len(arrows), len(self.drawing.links))
        for arrow in arrows:
            self.assertLessEqual({arrow.get("source"), arrow.get("target")}, ids)

    def test_facts_travel_with_their_source(self):
        queue = next(item for item in self.root if item.get("id") == "part:queue")
        api = next(item for item in self.root if item.get("id") == "part:api")
        self.assertEqual(queue.get("Owner"), "not known")
        self.assertEqual(api.get("Runs_on"), "3 servers (from: made up)")


class Mermaid(unittest.TestCase):
    def test_every_part_and_arrow(self):
        drawing = shop()
        text = to_mermaid(drawing)
        self.assertEqual(text.count("-->"), len(drawing.links))
        for part in drawing.parts.values():
            self.assertIn(part.name, text)

    def test_quotes_cannot_break_out(self):
        text = to_mermaid(build({"parts": {"a": 'Say "hi" #1 <b>'}}))
        self.assertIn("Say #quot;hi#quot; #35;1 #lt;b#gt;", text)


if __name__ == "__main__":
    unittest.main()
