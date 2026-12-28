# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.model import build
from engine.pack import shape_of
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


LINE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2"><path stroke="none" d="M0 0h24v24H0z" fill="none"/>'
    '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="m9 1v3"/></svg>'
)
SOLID = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -960 960 960">'
    '<circle cx="480" cy="-480" r="300"/></svg>'
)


class Shape(unittest.TestCase):
    def of(self, inside, box="0 0 24 24", more=""):
        return shape_of(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" {more}>{inside}</svg>'.encode()
        )

    def test_lines_on_the_usual_grid_are_a_plain_path(self):
        self.assertEqual(
            shape_of(LINE.encode()),
            (
                "M6 4h12a2 2 0 0 1 2 2v12a2 2 0 0 1 -2 2h-12"
                "a2 2 0 0 1 -2 -2v-12a2 2 0 0 1 2 -2ZM9 1v3",
                None,
            ),
        )

    def test_another_grid_and_filled_shapes_say_so(self):
        self.assertEqual(
            shape_of(SOLID.encode())[0],
            "fill 0 -960 960 960: M180 -480a300 300 0 1 0 600 0a300 300 0 1 0 -600 0Z",
        )
        pen = '<line x1="2" y1="2" x2="30" y2="2" stroke-width="2.5"/>'
        line = f'<g stroke="#000" fill="none">{pen}</g>'
        self.assertEqual(self.of(line, "0 0 32 32")[0], "line 0 0 32 32 2.5: M2 2L30 2")
        hole = '<path fill-rule="evenodd" d="M1 1h9v9h-9zM3 3h4v4h-4z"/>'
        self.assertTrue(self.of(hole, "0 0 16 16")[0].startswith("evenodd 0 0 16 16: M1 1"))

    def test_what_is_no_icon_of_a_pack(self):
        for inside, why in (
            ('<path d="M1 1h9" fill="red"/><path d="M1 1h9" fill="blue"/>', "own colours"),
            ('<path d="M1 1h9z" opacity=".2"/>', "see-through"),
            ('<path d="M1 1h9z" transform="scale(2)"/>', "moved"),
            ('<path d="M1 1h9z"/><path d="M1 1h9" fill="none" stroke="#111"/>', "filled"),
            (f'<path d="M1 1{"h1" * 4000}"/>', "limit"),
            ("", "parts"),
            ('<path d="M1 1h9z" onclick="x()"/>', "runs code"),
        ):
            shape, said = self.of(inside)
            self.assertIsNone(shape)
            self.assertIn(why, said)


class Packs(unittest.TestCase):
    """A project with a pack of lines and a pack of filled icons."""

    run_ = Command.run_

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        for id_, one in (("thin", LINE), ("solid", SOLID)):
            (self.folder / "icons" / id_).mkdir(parents=True)
            (self.folder / "icons" / id_ / "van.svg").write_text(one)
            (self.folder / "icons" / id_ / "LICENSE").write_text(f"The {id_} licence\n\n<keep> it")
        self.data, self.page = self.folder / "way.json", self.folder / "way.html"
        self.know(
            thin={"licence": "ISC", "notice": "icons/thin/LICENSE"},
            solid={"licence": "CC BY 4.0", "notice": "icons/solid/LICENSE", "credit": "By Solid"},
        )
        self.draw("thin/van")

    def know(self, **packs):
        packs = {id_: {"name": id_.title(), "from": "a.example", **p} for id_, p in packs.items()}
        (self.folder / "icons" / "icons.json").write_text(json.dumps({"packs": packs}))

    def draw(self, *icons):
        parts = {f"p{n}": {"name": f"Part {n}", "icon": icon} for n, icon in enumerate(icons)}
        self.data.write_text(json.dumps({"look": LOOK, "parts": parts}))

    def look(self):
        return build(json.loads(data_of(self.page.read_text()))).look

    def test_only_what_is_used_travels_with_its_notice(self):
        self.run_(0, "make", self.data)
        look = self.look()
        self.assertEqual(list(look["icons"]), ["thin/van"])
        self.assertEqual(list(look["packs"]), ["thin"])
        self.assertEqual(look["packs"]["thin"]["notice"], "The thin licence\n\n<keep> it")

    def test_the_page_needs_no_files_any_more(self):
        self.run_(0, "make", self.data)
        shutil.rmtree(self.folder / "icons")
        self.assertIn("Saved", self.run_(0, "change", self.page, '{"title": "Later"}'))
        self.assertEqual(self.look()["packs"]["thin"]["licence"], "ISC")

    def test_the_notice_is_in_every_file_and_a_credit_only_when_the_owner_wants_it(self):
        self.draw("thin/van", "solid/van")
        for kind in ("svg", "drawio", "excalidraw"):
            out = self.folder / f"out.{kind}"
            self.run_(0, "export", self.data, kind, "-o", out)
            text = out.read_text()
            self.assertIn("The thin licence", text)
            self.assertIn("The solid licence", text)
            self.assertNotIn("<keep>" if kind != "excalidraw" else "nothing", text)
        svg = (self.folder / "out.svg").read_text()
        self.assertIn(">By Solid</text>", svg)
        self.assertEqual(svg.count("By Solid"), 1)
        self.draw("thin/van")
        self.run_(0, "export", self.data, "svg", "-o", self.folder / "out.svg")
        self.assertNotIn("By Solid", (self.folder / "out.svg").read_text())

    def test_a_pack_without_a_licence_is_refused(self):
        self.know(thin={"licence": ""})
        self.assertIn("no licence, and that counts as not allowed", self.run_(1, "make", self.data))
        self.know()
        self.assertIn('The pack "thin" isn\'t in icons/icons.json', self.run_(1, "make", self.data))

    def test_what_is_missing_has_a_name(self):
        self.know(thin={"licence": "ISC"})
        self.draw("thin/van", "thin/ship")
        said = self.run_(0, "make", self.data)
        self.assertIn('The pack "thin" has no notice', said)
        self.assertIn("icons/thin/ship.svg isn't there", said)
        self.assertIn("M12 5.8", self.page.read_text())

    def test_only_an_icon_in_its_own_place_is_read(self):
        (self.folder / "van.svg").write_text(LINE)
        self.draw("../van")
        self.assertIn("isn't in icons/icons.json", self.run_(1, "make", self.data))


if __name__ == "__main__":
    unittest.main()
