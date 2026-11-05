# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import contextlib
import io
import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from engine.model import flat
from formats.data import to_text
from formats.page import data_of
from sketchif import main
from tests.support import ROOT, SMALL, example


class Command(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        self.page = self.folder / "shop.html"
        self.run_(0, "make", str(SMALL / "shop.json"), "-o", str(self.page))

    def run_(self, answer, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(main(list(words)), answer, out.getvalue())
        return out.getvalue()

    def data(self):
        return json.loads(data_of(self.page.read_text(encoding="utf-8")))

    def test_the_page_is_its_own_source(self):
        shop = example("shop")
        data = self.data()
        self.assertEqual({k: v for k, v in data.items() if k not in ("places", "sizes")}, shop)
        self.assertEqual(set(data["places"]), set(shop["parts"]))

    def test_a_change_keeps_every_place(self):
        before = self.data()["places"]
        said = self.run_(
            0,
            "change",
            str(self.page),
            '{"parts":{"cache":{"name":"Cache","is":"store","in":"own"}},'
            '"links":{"api > cache":"reads"}}',
        )
        self.assertIn("parts: added cache", said)
        after = self.data()["places"]
        self.assertEqual({id_: after[id_] for id_ in before}, before)
        self.assertIn("cache", after)

    def test_the_data_file_beside_the_page_changes_too(self):
        data = self.folder / "shop.json"
        shutil.copy(SMALL / "shop.json", data)
        self.assertIn("shop.json too", self.run_(0, "change", str(self.page), '{"title":"New"}'))
        self.assertEqual(json.loads(data.read_text())["title"], "New")
        self.assertNotIn("places", json.loads(data.read_text()))
        data.write_text('{"parts": {"other": "Other"}}')
        said = self.run_(0, "change", str(self.page), '{"title":"Newer"}')
        self.assertIn("not the same as the page", said)
        self.assertEqual(json.loads(data.read_text()), {"parts": {"other": "Other"}})

    def test_the_data_file_has_a_line_for_each_thing(self):
        for name in ("shop", "new-teammate", "search"):
            data = example(name)
            text = to_text({**data, "places": {"app": [0, 12]}})
            self.assertEqual(json.loads(text), {**data, "places": {"app": [0, 12]}})
            lines = text.splitlines()
            steps = [one[0] for run in data["runs"].values() for one in flat(run["steps"])]
            for one in (*data["parts"].values(), *steps):
                self.assertEqual(sum(json.dumps(one, ensure_ascii=False) in li for li in lines), 1)

    def test_a_page_from_before_the_boxes_grew_moves_apart_once(self):
        shop = example("shop")
        shop["places"] = {"app": [0, 0], "support": [0, 96], "api": [252, 48], "db": [444, 48]}
        old = self.folder / "old.json"
        old.write_text(json.dumps(shop))
        self.page = self.folder / "old.html"
        self.assertIn("moved apart once", self.run_(0, "make", str(old)))
        before = self.data()["places"]
        said = self.run_(0, "change", str(self.page), '{"title":"New"}')
        self.assertNotIn("moved apart", said)
        self.assertEqual(self.data()["places"], before)

    def test_a_bad_change_leaves_the_page_alone(self):
        before = self.page.read_text(encoding="utf-8")
        self.run_(1, "change", str(self.page), '{"links":{"api > nowhere":"x"}}')
        self.run_(1, "change", str(self.page), "not json")
        self.run_(1, "change", str(self.page), '{"look":{"font":"</style><script>"}}')
        self.assertEqual(self.page.read_text(encoding="utf-8"), before)

    def test_without(self):
        said = self.run_(0, "without", str(self.page), "pay")
        self.assertIn("A customer orders: stops at step 2 (the customer can't pay)", said)
        self.assertIn("The email goes out: works", said)

    def test_compare_two_pages(self):
        old = self.folder / "old.html"
        shutil.copy(self.page, old)
        self.run_(0, "change", str(self.page), '{"parts":{"db":{"name":"Shop data"}}}')
        said = self.run_(0, "compare", str(old), str(self.page))
        self.assertIn('name was "Orders", now "Shop data"', said)

    def test_every_view_of_every_run_is_on_the_page(self):
        page = self.page.read_text(encoding="utf-8")
        for run in self.data()["runs"]:
            for view in ("steps", "lanes"):
                self.assertEqual(page.count(f'data-view="{view}" data-run="{run}"'), 1)
        ids = re.findall(r'<(?:title|desc) id="([^"]+)"', page)
        self.assertEqual(len(ids), len(set(ids)), "Two pictures on one page need their own ids.")
        self.assertNotIn('id="views"', self.page_of({"parts": {"a": "A"}}))

    def test_the_page_works_offline_and_alone(self):
        page = self.page.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"(src|href)=.?https?:|url\(.?https?:|@import", page))
        ids = re.findall(r'<\w+[^>]* id="([^"]+)"', page)
        self.assertEqual(len(ids), len(set(ids)))

    def test_people_can_choose_every_look_and_the_plain_one(self):
        def looks(**data):
            page = self.page_of({"parts": {"a": "A"}, **data})
            found = re.search(r'id="looks">(.*?)</script>', page)[1]
            return json.loads(found)

        sea = {"name": "Sea", "font": "Georgia, serif"}
        self.assertEqual([one["id"] for one in looks()["looks"]], ["#first"])
        self.assertEqual(
            [(one["id"], one["look"]["name"]) for one in looks(look=sea, looks={"b": {}})["looks"]],
            [("#first", "Sea"), ("b", "Red and black"), ("#plain", "Red and black")],
        )
        self.assertEqual(looks(audience={"where": "wall"})["audience"]["where"], "wall")

    def test_a_drawing_without_a_run_has_nothing_to_present(self):
        page = self.page_of({"parts": {"a": "A"}})
        self.assertNotIn('id="show"', page)
        self.assertIn('id="export"', page)

    def page_of(self, data):
        small = self.folder / "small.json"
        small.write_text(json.dumps(data))
        self.run_(0, "make", str(small))
        return small.with_suffix(".html").read_text(encoding="utf-8")

    def test_a_view_can_be_exported(self):
        out = self.folder / "steps.svg"
        words = ("export", str(self.page), "svg", "--view", "steps", "-o", str(out))
        self.run_(0, *words, "--run", "email")
        self.assertIn("The email goes out, step by step", out.read_text(encoding="utf-8"))
        self.assertIn("order, email", self.run_(1, *words, "--run", "nothing"))

    def test_every_export(self):
        for kind, ending in (
            ("svg", "svg"),
            ("drawio", "drawio"),
            ("mermaid", "mmd"),
            ("json", "json"),
        ):
            self.run_(0, "export", str(self.page), kind)
            self.assertGreater((self.folder / f"shop.{ending}").stat().st_size, 200)

    def test_words_in_the_data_cannot_close_the_script(self):
        self.run_(
            0, "change", str(self.page), json.dumps({"title": "</script><script>alert(1)</script>"})
        )
        self.assertNotIn("<script>alert(1)", self.page.read_text(encoding="utf-8"))
        self.assertEqual(self.data()["title"], "</script><script>alert(1)</script>")

    def test_the_examples_are_right(self):
        """All of them can be drawn, and nobody has to be warned about their looks."""
        names = sorted((ROOT / "examples").glob("*.json"))
        self.assertEqual(len(names), 11)
        for path in names:
            looks = json.loads(path.read_text(encoding="utf-8"))
            looks = [looks["look"], *looks.get("looks", {}).values()]
            said = self.run_(0, "make", str(path), "-o", str(self.folder / "one.html"))
            for look in looks:
                self.assertNotIn(f"{look['name']}: ", said, path.name)

    def test_sources_are_looked_up(self):
        (self.folder / "README.md").write_text("Owners\n\nShop API: Shop team\n")
        facts = '{"Owner":["Shop team","README.md:%s"]}'
        for line, answer, said in ((3, 0, "Found in the files: 1 of"), (1, 1, "but line 3")):
            patch = '{"parts":{"api":{"facts":%s}}}' % (facts % line)
            self.run_(0, "change", str(self.page), patch)
            folder = str(self.folder)
            self.assertIn(said, self.run_(answer, "check", str(self.page), "--sources", folder))
        self.run_(1, "check", str(self.page), "--sources", str(self.folder / "nothing"))

    def test_the_page_remembers_what_was_found(self):
        (self.folder / "README.md").write_text("Shop API: Shop team\n")
        facts = {"Owner": ["Shop team", "README.md"], "Job": ["x", "README.md"]}
        patch = json.dumps({"parts": {"api": {"facts": facts}}})
        home = Path.cwd()
        self.addCleanup(os.chdir, home)
        os.chdir(self.folder)
        self.assertIn("in these words", self.run_(0, "change", str(self.page), patch))
        found = {"README.md\nShop team": 1, "README.md\nx": 0}
        self.assertEqual(self.data()["checked"], found)
        (self.folder / "far away").mkdir()
        os.chdir(self.folder / "far away")
        self.run_(0, "change", str(self.page), '{"parts":{"api":{"facts":{"Job":null}}}}')
        self.assertEqual(self.data()["checked"], {"README.md\nShop team": 1})

    def test_a_secret_stops_before_anything_is_saved(self):
        before = self.page.read_bytes()
        patch = '{"parts":{"db":{"facts":{"Password":["hunter2pass",".env"]}}}}'
        said = self.run_(1, "change", str(self.page), patch)
        self.assertIn("parts > db > facts > Password", said)
        self.assertNotIn("hunter2pass", said)
        self.assertEqual(self.page.read_bytes(), before)

    def test_other_pages_are_refused(self):
        other = self.folder / "other.html"
        other.write_text("<p>Hello</p>")
        self.assertIn("isn't a page from sketchif", self.run_(1, "show", str(other)))


if __name__ == "__main__":
    unittest.main()
