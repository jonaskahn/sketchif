# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.picture import MOST, PNG, as_copy, copy_problem, why_not
from formats.page import data_of
from sketchif import main
from tests.support import LOOK

START = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
SAIL = f'{START}<path d="M4 20L12 3l8 17z" fill="#0B6E4F"/></svg>'
ALLOWED = {"from": "Harbor Pay press page", "rule": "Allowed in diagrams, unchanged"}


def svg(inside):
    return f"{START}{inside}</svg>".encode()


class Safe(unittest.TestCase):
    def test_plain_files_are_fine(self):
        self.assertIsNone(why_not(SAIL.encode()))
        self.assertIsNone(why_not(PNG + b"rest"))
        self.assertIsNone(
            why_not(svg('<defs><linearGradient id="a"/></defs><rect fill="url(#a)"/>'))
        )

    def test_code_and_outside_links_are_refused(self):
        for inside in (
            "<script>alert(1)</script>",
            '<path onclick="alert(1)"/>',
            '<image href="https://example.com/x.png"/>',
            '<use href="https://example.com/x.svg#a"/>',
            '<rect fill="url(https://example.com/x)"/>',
            "<style>@import 'https://example.com/x.css'</style>",
            "<foreignObject><p>hi</p></foreignObject>",
            '<p xmlns="http://www.w3.org/1999/xhtml">hi</p>',
        ):
            self.assertTrue(why_not(svg(inside)), inside)

    def test_big_broken_and_strange_files_are_refused(self):
        self.assertIn("limit", why_not(b"x" * (MOST + 1)))
        for data in (b"", b"<svg", b"<html></html>", b"GIF89a", b"<!DOCTYPE svg><svg/>"):
            self.assertTrue(why_not(data), data)

    def test_a_copy_is_checked_again(self):
        self.assertIsNone(copy_problem(as_copy(SAIL.encode())))
        for bad in ("https://example.com/x.svg", 'data:image/png;base64,AA"/><script>', None):
            self.assertTrue(copy_problem(bad))
        self.assertTrue(copy_problem(as_copy(svg("<script/>"))))


class Command(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        (self.folder / "icons").mkdir()
        self.icon = self.folder / "icons" / "harbor-pay.svg"
        self.icon.write_text(SAIL)
        self.data = self.folder / "pay.json"
        self.page = self.folder / "pay.html"

    def write(self, **icon):
        icon = {"file": "icons/harbor-pay.svg", **icon}
        look = {**LOOK, "icons": {"harbor-pay": icon}}
        parts = {"pay": {"name": "Payments", "kind": "Harbor Pay", "icon": "harbor-pay"}}
        self.data.write_text(json.dumps({"look": look, "parts": parts}))

    def run_(self, answer, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(main([str(word) for word in words]), answer, out.getvalue())
        return out.getvalue()

    def test_the_file_goes_into_the_page_unchanged(self):
        self.write(**ALLOWED)
        self.run_(0, "make", self.data)
        self.assertIn(f'href="{as_copy(SAIL.encode())}"', self.page.read_text())

    def test_where_it_comes_from_and_its_rule_are_needed(self):
        self.write()
        said = self.run_(1, "make", self.data)
        self.assertIn('needs "from"', said)
        self.assertIn('needs "rule"', said)

    def test_an_unsafe_file_stops_the_command(self):
        self.write(**ALLOWED)
        self.icon.write_bytes(svg("<script/>"))
        self.assertIn("<script>", self.run_(1, "make", self.data))
        self.assertFalse(self.page.exists())

    def test_nothing_outside_the_project_is_read(self):
        self.write(**ALLOWED, file="../../etc/hostname")
        self.assertIn("isn't there", self.run_(0, "make", self.data))

    def test_the_page_keeps_its_icon_on_a_computer_without_the_file(self):
        self.write(**ALLOWED)
        self.run_(0, "make", self.data)
        shutil.rmtree(self.folder / "icons")
        self.run_(0, "change", self.page, '{"title": "New"}')
        page = self.page.read_text()
        self.assertIn(f'href="{as_copy(SAIL.encode())}"', page)
        self.assertEqual(
            json.loads(data_of(page))["look"]["icons"]["harbor-pay"]["from"], ALLOWED["from"]
        )

    def test_a_copy_that_somebody_changed_is_refused(self):
        self.write(**ALLOWED)
        self.run_(0, "make", self.data)
        self.icon.unlink()
        bad = as_copy(svg("<script/>"))
        self.page.write_text(self.page.read_text().replace(as_copy(SAIL.encode()), bad))
        self.assertIn("<script>", self.run_(1, "change", self.page, '{"title": "New"}'))

    def test_the_project_remembers_a_product(self):
        self.write(**ALLOWED)
        data = json.loads(self.data.read_text())
        icon = data["look"].pop("icons")["harbor-pay"]
        self.data.write_text(json.dumps(data))
        self.assertIn("nobody added yet: harbor-pay", self.run_(0, "make", self.data))
        (self.folder / "icons" / "icons.json").write_text(
            json.dumps({"icons": {"harbor-pay": icon}})
        )
        self.assertNotIn("nobody added", self.run_(0, "make", self.data))
        self.assertIn("<image", self.page.read_text())

    def test_the_project_remembers_a_sign_too(self):
        icon = {"file": "icons/harbor-pay.svg", **ALLOWED}
        known = {"icons": {"harbor-pay": icon}}
        (self.folder / "icons" / "icons.json").write_text(json.dumps(known))
        look = {**LOOK, "sign": {"icon": "harbor-pay"}}
        self.data.write_text(json.dumps({"look": look, "parts": {"a": "A"}}))
        self.run_(0, "make", self.data)
        self.assertIn('<image class="sign"', self.page.read_text())

    def test_the_icon_travels_in_an_svg(self):
        self.write(**ALLOWED)
        self.run_(0, "make", self.data)
        self.run_(0, "export", self.page, "svg")
        self.assertIn(as_copy(SAIL.encode()), self.page.with_suffix(".svg").read_text())

    def test_a_missing_file_means_letters(self):
        self.write(**ALLOWED)
        self.icon.unlink()
        self.assertIn("harbor-pay shows letters", self.run_(0, "make", self.data))
        self.assertIn(">Hp</text>", self.page.read_text())


if __name__ == "__main__":
    unittest.main()
