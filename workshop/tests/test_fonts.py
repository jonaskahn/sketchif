# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.fonts import MOST, START, bring_fonts
from engine.look import look_problems
from formats.page import data_of
from sketchif import main
from tests.support import LOOK

FONT = b"wOF2" + bytes(200)
LICENCE = "SIL OPEN FONT LICENSE Version 1.1 " * 10
HARBOUR = {
    "day": LOOK["day"],
    "font": {"title": "'Harbour Sans', Arial, sans-serif"},
    "fonts": {
        "Harbour Sans": {
            "from": "harbour-type.example",
            "rule": "SIL Open Font License 1.1",
            "licence": "fonts/OFL.txt",
            "files": [{"file": "fonts/harbour.woff2", "weight": "300 700"}],
        }
    },
}


class Fonts(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        (self.folder / "fonts").mkdir()
        (self.folder / "fonts" / "harbour.woff2").write_bytes(FONT)
        (self.folder / "fonts" / "OFL.txt").write_text(LICENCE)
        self.data = self.folder / "a.json"
        self.data.write_text(json.dumps({"parts": {"a": "A"}, "look": HARBOUR}))

    def run_(self, answer, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(main(list(words)), answer, out.getvalue())
        return out.getvalue()

    def look(self, **change):
        font = {**HARBOUR["fonts"]["Harbour Sans"], **change}
        return bring_fonts({**HARBOUR, "fonts": {"Harbour Sans": font}}, [self.folder])[0]

    def test_a_font_travels_with_its_licence(self):
        self.assertNotIn("don't have", self.run_(0, "make", str(self.data)))
        page = self.folder / "a.html"
        text = page.read_text(encoding="utf-8")
        font = json.loads(data_of(text))["look"]["fonts"]["Harbour Sans"]
        self.assertTrue(font["files"][0]["copy"].startswith(START))
        self.assertEqual(font["text"], LICENCE)
        self.assertNotIn("https://fonts.", text)
        shutil.rmtree(self.folder / "fonts")
        self.run_(0, "change", str(page), '{"title": "New"}')
        self.run_(0, "export", str(page), "svg")
        svg = (self.folder / "a.svg").read_text(encoding="utf-8")
        self.assertIn("@font-face{font-family:'Harbour Sans';font-weight:300 700;", svg)
        self.assertIn("SIL Open Font License 1.1, from harbour-type.example", svg)

    def test_only_an_open_font_may_travel(self):
        self.assertEqual(look_problems(self.look()), [])
        self.assertIn("open licence", look_problems(self.look(rule="Desktop use only"))[0])
        self.assertIn('"from"', look_problems(self.look(**{"from": ""}))[0])
        self.assertIn("text of its licence", look_problems(self.look(licence="fonts/no.txt"))[0])

    def test_other_files_are_refused(self):
        (self.folder / "fonts" / "big.woff2").write_bytes(FONT + bytes(MOST))
        (self.folder / "fonts" / "web.html").write_text("<script>")
        for name, why in (("big.woff2", "limit"), ("web.html", "no WOFF2")):
            said = look_problems(self.look(files=[f"fonts/{name}"]))
            self.assertIn(why, " ".join(said))

    def test_a_font_cannot_carry_code(self):
        for bad in (
            {"weight": "400;}</style>"},
            {"range": "U+0;}</style>"},
            {"copy": "https://example.com/a.woff2"},
            {"copy": f"{START}</style>"},
        ):
            one = {"file": "fonts/no.woff2", **bad}
            self.assertTrue(look_problems(self.look(files=[one])), bad)
        self.assertTrue(look_problems({**LOOK, "fonts": {"a'}</style>": {"files": [{}]}}}))
        self.assertTrue(look_problems({**LOOK, "fonts": ["x"]}))

    def test_a_missing_file_is_said(self):
        shutil.rmtree(self.folder / "fonts")
        (self.folder / "fonts").mkdir()
        (self.folder / "fonts" / "OFL.txt").write_text(LICENCE)
        self.assertIn("harbour.woff2 isn't there", self.run_(0, "make", str(self.data)))


if __name__ == "__main__":
    unittest.main()
