# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import json
import re
import unittest
from html import unescape
from pathlib import Path

from engine.compose import compose
from engine.fit import ROOM, fitted, measure
from engine.lanes import paint_lanes
from engine.look import full_look
from engine.model import build
from engine.paint import paint
from engine.steps import paint_steps

from .support import ROOT

REAL = json.loads(Path(__file__).with_name("widths.json").read_text(encoding="utf-8"))
SIZE = re.compile(r'<text [^>]*font-size="([^"]+)" font-weight="(\d+)"[^>]*>([^<]*)</text>')
ONE = '<text x="1" font-size="12" font-weight="600" fill="red" data-fit="{} 62">{}</text>'


class Fit(unittest.TestCase):
    def test_no_font_is_wider_than_we_think(self):
        for font, weights in REAL["fonts"].items():
            for weight, widths in weights.items():
                for word, real in zip(REAL["words"], widths, strict=True):
                    ours = measure(word, 100, int(weight), f"'{font}', sans-serif")
                    self.assertGreaterEqual(ours * 1.01, real, (font, weight, word))

    def test_common_fonts_keep_their_size(self):
        svg = ONE.format("label", "start date")
        for font in ("Arial, sans-serif", "'Segoe UI', Roboto", "Georgia, serif"):
            self.assertIn('font-size="12"', fitted(svg, font))

    def test_a_wide_font_gets_smaller_and_all_of_one_kind_together(self):
        svg = ONE.format("label", "start date") + ONE.format("label", "a") + ONE.format("name", "b")
        sizes = [float(size) for size, _, _ in SIZE.findall(fitted(svg, "Verdana, sans-serif"))]
        self.assertLess(sizes[0], 12)
        self.assertEqual(sizes[0], sizes[1])
        self.assertEqual(sizes[2], 12)
        self.assertNotIn("data-fit", fitted(svg, "Verdana"))

    def test_every_word_has_room_in_every_view(self):
        data = json.loads((ROOT / "examples/new-teammate.json").read_text(encoding="utf-8"))
        drawing = build(data)
        run = next(iter(drawing.runs.values()))
        for font in ("Verdana, sans-serif", "'IBM Plex Mono', monospace", "Unbounded"):
            look = full_look({**data["look"], "font": {"title": font, "text": font}})
            css = {name: f"var(--{name})" for name in look["day"]}
            for draw in (
                lambda look, css: paint(drawing, compose(drawing), look, css),
                lambda look, css: paint_steps(drawing, run, look, css),
                lambda look, css: paint_lanes(drawing, run, look, css),
            ):
                page, said = draw(look, css), {}
                for size, weight, words in SIZE.findall(draw(look, None)):
                    now = measure(unescape(words), float(size), int(weight), font)
                    said.setdefault(unescape(words), []).append(now)
                rooms = [(float(one[3]), unescape(one[5])) for one in ROOM.finditer(page)]
                self.assertGreater(len(rooms), 15)
                for room, words in rooms:
                    self.assertLessEqual(min(said[words]), room * 1.02, (font, words))


if __name__ == "__main__":
    unittest.main()
