# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from engine.model import flat
from formats.data import to_text
from formats.page import data_of
from sketchif import COMMANDS, main
from tests.support import LOOK, ROOT, SMALL, example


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

    def test_a_change_of_the_data_file_keeps_every_place(self):
        data = self.folder / "shop.json"
        shutil.copy(SMALL / "shop.json", data)
        before = self.data()["places"]
        self.run_(0, "change", str(data), '{"parts":{"cache":"Cache"},"links":{"api > cache":"x"}}')
        self.assertIn("cache", json.loads(data.read_text())["parts"])
        self.assertNotIn("places", json.loads(data.read_text()))
        after = self.data()["places"]
        self.assertEqual({id_: after[id_] for id_ in before}, before)
        # The page now holds this data, so drawing it once more moves nothing either.
        page = self.page.read_text(encoding="utf-8")
        self.assertNotIn("new places", self.run_(0, "make", str(data)))
        self.assertEqual(self.data()["places"], after)
        self.assertEqual(self.page.read_text(encoding="utf-8"), page)

    def test_a_change_without_a_page_beside_it_says_that_boxes_will_move(self):
        data = self.folder / "alone.json"
        shutil.copy(SMALL / "shop.json", data)
        said = self.run_(0, "change", str(data), '{"parts":{"cache":"Cache"}}')
        self.assertIn("There is no page", said)
        self.assertIn("arranges all boxes anew", said)
        self.assertNotIn("no page", self.run_(0, "change", str(data), '{"title":"New"}'))

    def test_drawing_the_same_data_twice_gives_the_same_page(self):
        page = self.folder / "film.html"
        words = ("make", str(ROOT / "examples" / "jellyfin.json"), "-o", str(page))
        self.run_(0, *words)
        first = page.read_text(encoding="utf-8")
        self.run_(0, *words)
        self.assertEqual(page.read_text(encoding="utf-8"), first)

    def test_a_drawing_with_smaller_ones_keeps_them_together_too(self):
        data = self.folder / "k.json"
        shutil.copy(ROOT / "examples" / "kubernetes.json", data)
        self.page = data.with_suffix(".html")
        self.run_(0, "make", str(data))
        self.assertIn("k.json too", self.run_(0, "change", str(self.page), '{"title":"New"}'))
        before = self.data()
        self.run_(0, "change", str(data), '{"inner":{"filter":{"parts":{"fit":{"name":"Room"}}}}}')
        after = self.data()
        self.assertEqual(after["inner"]["filter"]["parts"]["fit"]["name"], "Room")
        for id_, one in before["inner"].items():
            self.assertEqual(after["inner"][id_]["places"], one["places"])
        self.assertEqual(after["places"], before["places"])

    def test_new_data_gets_new_places_and_says_so(self):
        data = self.folder / "shop.json"
        shop = example("shop")
        data.write_text(json.dumps({**shop, "title": "Another shop"}))
        self.assertNotIn("new places", self.run_(0, "make", str(data)))
        shop["parts"] |= {f"n{i}": f"New {i}" for i in range(6)}
        shop["links"] |= {f"app > n{i}": "x" for i in range(6)}
        data.write_text(json.dumps(shop))
        self.assertIn("new places", self.run_(0, "make", str(data)))

    def test_a_chosen_look_reaches_the_data_file_too(self):
        data, here = self.folder / "s.json", os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(self.folder)
        own = {"file": "own.svg", "from": "us", "rule": "ours"}
        shop = {**example("shop"), "look": {**LOOK, "name": "One", "font": "Georgia, serif"}}
        shop["looks"] = {"two": {**LOOK, "name": "Two", "font": "Verdana, sans-serif"}}
        shop["look"]["icons"] = {"own": own}
        shop["parts"]["api"]["icon"] = "own"
        Path("own.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="M0 0h9v9z"/></svg>'
        )
        data.write_text(json.dumps(shop))
        self.page = data.with_suffix(".html")
        self.run_(0, "make", str(data))
        self.assertIn("s.json too", self.run_(0, "choose", str(self.page), "2"))
        look = json.loads(data.read_text())["look"]
        self.assertEqual((look["name"], look["icons"]), ("Two", {"own": own}))
        self.run_(0, "make", str(data))
        self.assertEqual(self.data()["look"]["name"], "Two")

    def test_a_theme_that_the_page_saved(self):
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(self.folder)
        theme = self.folder / "shop.look.json"
        theme.write_text(json.dumps({**LOOK, "name": "Mine", "corner": 3}))
        self.assertIn("Took Mine", self.run_(0, "choose", str(self.page), str(theme)))
        self.assertEqual(self.data()["look"]["corner"], 3)
        theme.write_text('{"parts": {}}')
        self.assertIn("no theme", self.run_(1, "choose", str(self.page), str(theme)))
        self.run_(1, "choose", str(self.page), "shop.look.json", "--icons", "1")

    def test_a_drawing_without_a_look_waits_for_one(self):
        shop, file = example("shop"), self.folder / "bare.json"
        look = shop.pop("look")
        file.write_text(json.dumps(shop))
        self.assertIn("Make one from its own context", self.run_(1, "make", str(file)))
        self.assertFalse(file.with_suffix(".html").exists())
        self.assertIn("no look yet", self.run_(1, "export", str(file), "svg"))
        # Everything that shows no colours works without one.
        self.assertIn("no look yet", self.run_(0, "check", str(file)))
        self.run_(0, "without", str(file), "db")
        self.run_(0, "export", str(file), "mermaid")
        self.run_(0, "change", str(file), '{"title": "New"}')
        self.run_(0, "change", str(file), json.dumps({"look": look}))
        self.run_(0, "make", str(file))

    def test_a_page_from_before_keeps_what_people_saw(self):
        """Until 0.11, a look could leave out everything, and the skill had one for everybody."""
        page = self.page.read_text(encoding="utf-8")
        data, seen = self.data(), dict(LOOK)
        data.pop("look")
        text = json.dumps(data).replace("<", "\\u003c")
        page = re.sub(r'(id="drawing">).*?(</script>)', lambda m: m[1] + text + m[2], page)
        old = page.replace(',"alone":1}', "}")
        self.assertNotEqual(old, page)
        self.page.write_text(old, encoding="utf-8")
        self.run_(0, "export", str(self.page), "svg")
        self.run_(0, "change", str(self.page), '{"title": "New"}')
        now = self.data()["look"]
        self.assertEqual({name: now[name] for name in seen}, seen)
        # The data file beside it has no look either, and takes the one of the page.
        file = self.folder / "shop.json"
        file.write_text(json.dumps({k: v for k, v in example("shop").items() if k != "look"}))
        self.run_(0, "make", str(file))
        self.assertEqual(self.data()["look"]["day"], LOOK["day"])

    def test_the_look_can_be_read(self):
        self.run_(0, "change", str(self.page), '{"look":{"name":"Blue","font":"Verdana"}}')
        self.assertEqual(
            json.loads(self.run_(0, "show", str(self.page), "look")),
            {"look": {**LOOK, "name": "Blue", "font": "Verdana"}},
        )
        self.assertNotIn("look", json.loads(self.run_(0, "show", str(self.page))))

    def test_options_without_an_effect_are_refused(self):
        for words in (
            ("export", "svg", "--view", "steps", "--tall"),
            ("export", "json", "--tall"),
            ("export", "svg", "--run", "nobody"),
            ("export", "drawio", "--all"),
            ("export", "svg", "--all", "--view", "steps"),
            ("export", "svg", "--bare"),
        ):
            self.assertIn("Fix:", self.run_(1, words[0], str(self.page), *words[1:]))
        self.assertIn("-o", self.run_(1, "compare", str(self.page), str(self.page), "--tall"))

    def test_help_names_every_option(self):
        for name, (how, _) in COMMANDS.items():
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                main([name, "--help"])
            real = set(re.findall(r"(?<![\w-])--?[a-z]+", out.getvalue().split("options:")[1]))
            said = set(re.findall(r"(?<![\w-])--?[a-z]+", how))
            self.assertEqual(real - {"-h", "--help", "--out"}, said, name)

    def test_a_reader_may_stop_early(self):
        words = f"{sys.executable} {ROOT}/skills/sketchif/scripts/sketchif.py show {self.page}"
        done = subprocess.run(
            ["sh", "-c", f"{words} | head -c 1"], capture_output=True, text=True, check=True
        )
        self.assertEqual(done.stderr, "")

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
        self.assertNotIn('id="views"', self.page_of({"parts": {"a": "A"}, "edit": False}))

    def test_the_page_works_offline_and_alone(self):
        page = self.page.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"(src|href)=.?https?:|url\(.?https?:|@import", page))
        ids = re.findall(r'<\w+[^>]* id="([^"]+)"', page)
        self.assertEqual(len(ids), len(set(ids)))

    def test_people_can_choose_every_look_and_no_other_one(self):
        def looks(**data):
            page = self.page_of({"parts": {"a": "A"}, **data})
            found = re.search(r'id="looks">(.*?)</script>', page)[1]
            return json.loads(found)

        sea = {**LOOK, "name": "Sea", "font": "Georgia, serif"}
        self.assertEqual([one["id"] for one in looks()["looks"]], ["#first"])
        self.assertEqual(
            [
                (one["id"], one["look"]["name"])
                for one in looks(look=sea, looks={"b": LOOK})["looks"]
            ],
            [("#first", "Sea"), ("b", "Tracing paper")],
        )
        self.assertEqual(looks(audience={"where": "wall"})["audience"]["where"], "wall")

    def test_a_drawing_without_a_run_has_nothing_to_present(self):
        page = self.page_of({"parts": {"a": "A"}, "edit": False})
        self.assertNotIn('id="show"', page)
        self.assertIn('id="export"', page)

    def page_of(self, data):
        small = self.folder / "small.json"
        small.write_text(json.dumps({"look": LOOK, **data}))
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
            ("excalidraw", "excalidraw"),
            ("mermaid", "mmd"),
            ("json", "json"),
        ):
            self.run_(0, "export", str(self.page), kind)
            self.assertGreater((self.folder / f"shop.{ending}").stat().st_size, 200)

    def test_a_file_for_strangers_has_no_facts(self):
        fact = {"Limit": {"value": "40 a minute", "source": "secret/plan.md:3"}}
        self.run_(0, "change", str(self.page), json.dumps({"parts": {"api": {"facts": fact}}}))
        for bare, there in (((), self.assertIn), (("--bare",), self.assertNotIn)):
            self.run_(0, "export", str(self.page), "drawio", *bare)
            text = (self.folder / "shop.drawio").read_text(encoding="utf-8")
            for word in ("40 a minute", "secret/plan.md", 'sketchif="', "Limit"):
                there(word, text)

    def test_words_in_the_data_cannot_close_the_script(self):
        self.run_(
            0, "change", str(self.page), json.dumps({"title": "</script><script>alert(1)</script>"})
        )
        self.assertNotIn("<script>alert(1)", self.page.read_text(encoding="utf-8"))
        self.assertEqual(self.data()["title"], "</script><script>alert(1)</script>")

    def test_the_examples_are_right(self):
        """All of them can be drawn, and their looks only have the remarks that we know."""
        known = ("most people don't have", "in a small dark shape")
        names = sorted((ROOT / "examples").glob("*.json"))
        self.assertEqual(len(names), 15)
        for path in names:
            looks = json.loads(path.read_text(encoding="utf-8"))
            looks = [looks["look"], *looks.get("looks", {}).values()]
            said = self.run_(0, "make", str(path), "-o", str(self.folder / "one.html"))
            for look in looks:
                own = [line for line in said.splitlines() if line.startswith(f"{look['name']}: ")]
                self.assertEqual([x for x in own if not any(k in x for k in known)], [], path.name)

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
