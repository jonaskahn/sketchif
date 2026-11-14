# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The running icon: even on every side, safe, and there after a choice."""

import base64
import contextlib
import io
import json
import os
import re
import tempfile
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path

from engine.choice import options
from engine.compose import compose
from engine.look import full_look, look_problems
from engine.model import build
from engine.rider import balance, riders, uneven
from engine.taste import habits
from formats.page import to_page
from sketchif import main

from .support import LOOK, ROOT, example

NOZZLE = "M6 3h12v7l-6 9-6-9z"
CARD = "M2 6h20v12h-20z"


def copy(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


class Balance(unittest.TestCase):
    def test_the_middle_is_where_the_weight_is(self):
        x, y, sides, over = balance(NOZZLE)
        self.assertAlmostEqual(x, 12, places=2)
        self.assertLess(y, 9.5)
        self.assertGreater(sides, 0.99)
        self.assertLess(over, 0.85)

    def test_only_a_shape_with_a_front_has_to_turn(self):
        self.assertIsNone(uneven(LOOK["rider"]))
        self.assertIsNone(uneven({"path": CARD}))
        arrow = "M4 5h13l4 7-4 7h-13z"
        self.assertIsNone(uneven({"path": arrow, "turn": True}))
        self.assertEqual(uneven({"path": NOZZLE})[0], "a_stays")
        self.assertEqual(uneven({"path": NOZZLE, "turn": True})[0], "a_turns")

    def test_the_script_says_which_one_leans(self):
        look = {**LOOK, "riders": [{"name": "Nozzle", "path": NOZZLE}]}
        [line] = habits(full_look(look))
        self.assertIn('running icon "Nozzle"', line)

    def test_every_example_has_three_even_ones_and_recommends_the_first(self):
        for path in sorted((ROOT / "examples").glob("*.json")):
            look = json.loads(path.read_text(encoding="utf-8"))["look"]
            with self.subTest(path.name):
                self.assertEqual(len(look["riders"]), 2)
                self.assertTrue(look["rider"]["why"])
                for rider in (look["rider"], *look["riders"]):
                    self.assertIsNone(uneven(rider), rider["name"])

    def test_a_picture_shows_each_one_in_all_four_directions(self):
        front = {"name": "Boat & co", "path": "M4 5h13l4 7-4 7h-13z", "turn": True}
        svg = riders(
            full_look({**LOOK, "rider": front, "riders": [{"path": "M2 12h20", "line": True}]})
        )
        root = xml.fromstring(svg)
        ways = [
            [re.search(r"rotate\(([\d.-]+)\)", one.get("transform"))[1] for one in (g, g[1])]
            for g in root.findall("{http://www.w3.org/2000/svg}g")
        ]
        self.assertEqual([around for around, _ in ways], ["0", "0", "90", "180", "270"] * 2)
        self.assertEqual({back for _, back in ways[:5]}, {"0"})
        self.assertEqual([back for _, back in ways[5:]], ["0", "0", "-90", "-180", "-270"])
        self.assertIn("Boat &amp; co", svg)


class Safe(unittest.TestCase):
    def test_a_pasted_picture_goes_through_the_rules_of_an_icon_file(self):
        good = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="M0 0h9"/></svg>'
        self.assertEqual(look_problems({**LOOK, "rider": {"copy": copy(good)}}), [])
        for bad in (
            copy(good.replace("<path", '<path onclick="x()"')),
            copy(good.replace("path", "script")),
            "https://example.com/a.svg",
        ):
            self.assertIn("no safe SVG", look_problems({**LOOK, "rider": {"copy": bad}})[0])

    def test_a_list_that_is_too_long_or_no_list(self):
        for wrong in ({"path": CARD}, [{"path": CARD}] * 9):
            self.assertIn('"riders" is a list', look_problems({**LOOK, "riders": wrong})[0])
        self.assertIn('"riders" 1', look_problems({**LOOK, "riders": [{"path": "x()"}]})[0])


class Chosen(unittest.TestCase):
    def test_the_running_icons_stay_when_people_take_another_look(self):
        self.addCleanup(os.chdir, Path.cwd())
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            file, data = Path("new.json"), example("new-teammate")
            file.write_text(json.dumps(data), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["choose", "new.json", "2"]), 0)
            now = json.loads(file.read_text(encoding="utf-8"))
            os.chdir(ROOT)
        self.assertEqual(now["look"]["riders"], data["look"]["riders"])
        self.assertTrue(all("riders" not in look for look in now["looks"].values()))

    def test_another_look_has_the_running_icon_of_the_drawing(self):
        gear = {"name": "Card", "path": CARD}
        other = {name: value for name, value in LOOK.items() if name != "rider"}
        look = {**LOOK, "rider": gear, "riders": [LOOK["rider"]]}
        drawing = build({"parts": {"a": "A"}, "look": look, "looks": {"b": other}})
        page = to_page(drawing, compose(drawing))
        looks = json.loads(re.search(r'id="looks">(.*?)</script>', page)[1])["looks"]
        self.assertEqual([one["look"]["rider"]["name"] for one in looks], ["Card", "Card"])
        self.assertEqual(options(drawing)[1][1]["riders"], [LOOK["rider"]])


if __name__ == "__main__":
    unittest.main()
