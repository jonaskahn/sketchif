# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Free looks: every shape, edge and colour, three looks to choose from, and the choice itself."""

import base64
import contextlib
import io
import json
import os
import random
import re
import tempfile
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path

from engine.brand import brand
from engine.choice import KEPT, board, options
from engine.colour import contrast, mix
from engine.compose import compose
from engine.lanes import paint_lanes
from engine.look import CHOICES, full_look, look_problems
from engine.model import build
from engine.paint import paint
from engine.steps import paint_steps
from engine.taste import like_another, look_notes, too_close
from formats.drawio import to_drawio
from formats.mermaid import to_mermaid
from sketchif import main

from .support import LOOK, ROOT, example, random_system

SAIL = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 24"><path d="M4 20L12 3l8 17z"/></svg>'
)
STRIPS = ("solid", "soft", "open")


def any_colour(pick):
    return "#" + "".join(pick.choice("0123456789ABCDEF") for _ in range(6))


def random_look(seed):
    """A look that nobody would make, but that the rules allow."""
    pick = random.Random(seed)
    look = {name: pick.choice(words) for name, words in CHOICES.items()}
    if look["shape"] != "round" and look["side"] in STRIPS:
        look["side"] = "badge"
    look |= {"corner": pick.randint(0, 28), "line": pick.choice([0, 1, 1.5, 2, 4])}
    look |= {"bend": pick.randint(0, 24), "head": pick.choice([0.6, 1, 1.2])}
    look |= {
        name: [any_colour(pick) for _ in range(pick.randint(0, 6))] for name in ("fills", "zones")
    }
    page = any_colour(pick)
    end = max(("#000000", "#FFFFFF"), key=lambda one: contrast(one, page))
    # A little away from the words, so that they stay readable there too.
    zone = mix(page, "#FFFFFF" if end == "#000000" else "#000000", 0.05)
    colours = {"page": page, "zone": zone, "box": page, "rim": mix(page, end, 0.3)}
    colours |= {name: end for name in ("ink", "quiet", "line")}
    look["day"] = look["night"] = {**colours, "signal": any_colour(pick)}
    size = {"size": pick.randint(20, 60), "weight": pick.choice([300, 700, 900])}
    look["font"] = {"title": "Georgia, serif", "text": "Arial, sans-serif", **size}
    look["font"]["names"] = pick.choice(["text", "title"])
    return look


def run(*words):
    said = io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
        code = main([str(word) for word in words])
    return code, said.getvalue()


class Free(unittest.TestCase):
    def test_any_look_that_is_allowed_can_be_drawn_and_read(self):
        first, last = map(int, os.environ.get("SYSTEMS", "0:10").split(":"))
        for seed in range(first, last):
            look, data = random_look(seed), random_system(seed)
            with self.subTest(seed=seed):
                self.assertEqual(look_problems(look), [])
                drawing = build(data)
                sheet, full = compose(drawing), full_look(look, drawing.groups)
                ink = full["day"]
                for n in range(len(full["fills"])):
                    self.assertGreaterEqual(contrast(ink[f"word{n}"], ink[f"fill{n}"]), 4.5)
                    self.assertGreaterEqual(contrast(ink[f"hush{n}"], ink[f"fill{n}"]), 4.5)
                self.assertGreaterEqual(contrast(ink["tip"], ink["page"]), 3)
                svg = paint(drawing, sheet, full)
                xml.fromstring(svg)
                self.assertNotRegex(svg, r"None|nan|\{|inf\b")
                xml.fromstring(to_drawio(drawing, sheet, full))
                to_mermaid(drawing, full)

    def test_every_view_wears_every_look(self):
        for seed in range(24):
            drawing = build(example("shop"))
            look = full_look(random_look(seed), drawing.groups)
            for draw in (paint_steps, paint_lanes):
                for one in drawing.runs.values():
                    xml.fromstring(draw(drawing, one, look))

    def test_a_look_never_moves_a_box(self):
        drawing = build(example("shop"))
        sheet = compose(drawing)
        words = r'<text x="([\d.-]+)" y="([\d.-]+)"[^>]*>Shop API<'
        plain = re.search(words, paint(drawing, sheet, full_look({**LOOK, "side": "plain"})))
        for shape in CHOICES["shape"]:
            look = full_look({**LOOK, "side": "plain", "shape": shape, "edge": "offset"})
            self.assertEqual(re.search(words, paint(drawing, sheet, look)).groups(), plain.groups())

    def test_a_pale_main_run_gets_a_dark_edge(self):
        drawing = build(example("shop"))
        sheet, colours = compose(drawing), full_look(LOOK)["day"]
        for signal, edged in (("#FFE100", True), ("#0A3D91", False)):
            day = {
                name: colours[name]
                for name in ("page", "zone", "box", "ink", "quiet", "line", "rim")
            }
            look = full_look({**LOOK, "day": {**day, "signal": signal}}, drawing.groups)
            self.assertEqual('class="case"' in paint(drawing, sheet, look), edged)

    def test_no_line_still_shows_arrows_and_what_is_not_ours(self):
        drawing = build(example("shop"))
        svg = paint(
            drawing,
            compose(drawing),
            full_look({**LOOK, "line": 0, "edge": "none", "side": "badge"}),
        )
        self.assertNotRegex(svg, r'class="line"[^>]*stroke-width="0"')
        self.assertRegex(svg, r'stroke-width="1" stroke-dasharray="6 4"')

    def test_what_is_not_allowed(self):
        for look, words in (
            ({"shape": "cut"}, "needs"),
            ({"fills": ["red"]}, "fills"),
            ({"font": {"title": "A", "text": "A", "size": 90}}, "size"),
            ({"sign": {"icon": "x"}}, "has a file"),
            ({"why": "x" * 200}, "short"),
        ):
            self.assertIn(words, " ".join(look_problems({**LOOK, **look})))


class Choose(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.file = Path("new.json")
        self.file.write_text(json.dumps(example("new-teammate")), encoding="utf-8")

    def data(self):
        return json.loads(self.file.read_text(encoding="utf-8"))

    def test_three_looks_in_one_picture(self):
        code, said = run("looks", self.file)
        self.assertEqual(code, 0)
        self.assertIn("1. Sticky notes (recommended: ", said)
        self.assertNotIn("too close", said)
        svg = Path("new-looks.svg").read_text(encoding="utf-8")
        root = xml.fromstring(svg)
        self.assertEqual(len(root.findall("{http://www.w3.org/2000/svg}svg")), 3)
        self.assertEqual(svg.count(">Recommended<"), 1)
        ids = re.findall(r'\bid="([^"]+)"', svg)
        self.assertEqual(len(ids), len(set(ids)))

    def test_a_wide_drawing_stands_in_rows(self):
        data = example("new-teammate")
        data["parts"] = {f"p{n}": f"Part {n}" for n in range(6)}
        data["links"] = {f"p{n} > p{n + 1}": "" for n in range(5)}
        data |= {"runs": {}, "groups": {}}
        data.pop("show", None)
        drawing = build(data)
        root = xml.fromstring(board(drawing, compose(drawing)))
        places = {
            (one.get("x"), one.get("y")) for one in root.findall("{http://www.w3.org/2000/svg}svg")
        }
        self.assertEqual(len(places), 3)

    def test_the_project_remembers_a_mix(self):
        before = self.data()
        code, said = run("choose", self.file, 1, "--colours", 2, "--icons", 3)
        self.assertEqual(code, 0, said)
        now = self.data()
        self.assertEqual(now["look"]["day"], before["looks"]["ribbon"]["day"])
        self.assertEqual(now["look"]["side"], "none")
        self.assertEqual(now["look"]["font"], before["look"]["font"])
        self.assertEqual(set(now["looks"]), {"ribbon", "evening"})
        self.assertNotIn("why", now["look"])
        self.assertEqual(now["look"]["name"], "Sticky notes and Evening desk and Blue ribbon")
        # The next drawing of the project takes it, and says so.
        Path("next.json").write_text(
            '{"format": 1, "parts": {"a": "A", "b": "B"}}', encoding="utf-8"
        )
        code, said = run("make", "next.json")
        self.assertEqual(code, 0, said)
        self.assertIn(KEPT, said)
        self.assertIn(
            before["looks"]["ribbon"]["day"]["page"], Path("next.html").read_text(encoding="utf-8")
        )

    def test_a_running_icon_stays_with_its_drawing(self):
        gear = {"name": "Gear", "path": "M4 4h16v16h-16z"}
        data = self.data()
        data["look"] |= {"rider": gear, "riders": [gear]}
        self.file.write_text(json.dumps(data), encoding="utf-8")
        run("choose", self.file, 1)
        self.assertEqual(self.data()["look"]["rider"], gear)
        kept = json.loads(Path(KEPT).read_text(encoding="utf-8"))
        self.assertFalse({"rider", "riders"} & set(kept["look"]))
        # An older file may still have one.
        kept["look"]["rider"] = gear
        Path(KEPT).write_text(json.dumps(kept), encoding="utf-8")
        Path("next.json").write_text('{"parts": {"a": "A"}}', encoding="utf-8")
        said = run("make", "next.json")[1]
        self.assertIn("no running icon of its own", said)

    def test_the_colours_stay_as_people_saw_them(self):
        data = self.data()
        ribbon = data["looks"]["ribbon"]
        ribbon |= {"side": "solid", "shape": "round", "fills": ["#FFFFFF", "#FFC933"]}
        self.file.write_text(json.dumps(data), encoding="utf-8")
        run("choose", self.file, 1, "--colours", 2)
        # A store is dark beside a dark strip, and it stays dark without the strip.
        fills = ["#FFFFFF", "#FFC933", "#FFFFFF", ribbon["day"]["ink"], "#FFFFFF", "#FFC933"]
        self.assertEqual(self.data()["look"]["fills"], fills)

    def test_a_drawing_with_its_own_look_keeps_it(self):
        run("choose", self.file, 2)
        own = {
            "format": 1,
            "parts": {"a": "A"},
            "look": example("new-teammate")["looks"]["evening"],
        }
        Path("own.json").write_text(json.dumps(own), encoding="utf-8")
        self.assertNotIn(KEPT, run("make", "own.json")[1])

    def test_an_export_of_the_data_wears_the_chosen_look_too(self):
        run("choose", self.file, 2)
        Path("bare.json").write_text(json.dumps({"format": 1, "parts": {"a": "A"}}), "utf-8")
        for words in (("export", "bare.json", "svg"), ("check", "bare.json")):
            code, said = run(*words)
            self.assertEqual(code, 0, said)
            self.assertNotIn("no look yet", said)
        self.assertIn('fill="#', Path("bare.svg").read_text("utf-8"))

    def test_wrong_numbers_and_one_look_are_refused(self):
        self.assertIn("There is no look 7", run("choose", self.file, 7)[1])
        one = {"format": 1, "parts": {"a": "A"}, "look": LOOK}
        Path("one.json").write_text(json.dumps(one), encoding="utf-8")
        self.assertEqual(run("looks", "one.json")[0], 1)

    def test_looks_that_are_too_close(self):
        looks = [full_look(look) for _, look in options(build(self.data()))]
        self.assertIsNone(too_close(looks[0], looks[1]))
        self.assertIn("page colour", too_close(looks[0], {**looks[0]}))
        other = {**looks[0], "day": looks[1]["day"]}
        self.assertIn("title font", too_close(looks[0], other))

    def test_another_drawing_with_the_same_colours(self):
        one = full_look(self.data()["look"])
        near = {**one, "day": {**one["day"], "ink": "#000000"}}
        self.assertEqual(like_another(near, {"map.json": one}), "map.json")
        self.assertIsNone(like_another(one, {"map.json": one}))  # on purpose: they belong together
        data = self.data()
        data["look"]["day"]["ink"] = "#000000"
        Path("second.json").write_text(json.dumps(data), encoding="utf-8")
        Path("broken.json").write_text("[1", encoding="utf-8")
        Path("list.json").write_text("[1]", encoding="utf-8")
        for command in ("make", "looks"):
            self.assertIn(f"{self.file.name} has almost", run(command, "second.json")[1])


class Calm(unittest.TestCase):
    """Too much at the same time, and what nobody chose. All of it is only a warning."""

    def says(self, **changes):
        look = {**LOOK, "line": 1, "day": {**LOOK["day"], "page": "#ECEDF3", "zone": "#DFE1EB"}}
        look |= {name: value for name, value in changes.items() if name != "day"}
        look["day"] = {**look["day"], **changes.get("day", {})}
        return " ".join(look_notes(full_look(look)))

    def test_quiet_looks_get_no_warning(self):
        self.assertEqual(look_notes(full_look(LOOK)), [])
        self.assertEqual(self.says(fills=["#FFFFFF", "#DDE3F4"]), "")

    def test_too_much_at_the_same_time(self):
        strong = ["#FFD23F", "#14226B", "#C2185B"]
        self.assertIn("whole page", self.says(day={"page": "#F2703A"}))
        self.assertIn("strong together", self.says(day={"page": "#C6D6FF"}, fills=strong[:1]))
        self.assertIn("3 strong box colours", self.says(fills=strong))
        self.assertIn("3 groups", self.says(zones=strong))
        self.assertEqual(self.says(fills=strong[:1]), "")

    def test_the_next_habits(self):
        self.assertIn("teal", self.says(day={"signal": "#06756E"}))
        self.assertIn("hard edge", self.says(edge="block", line=2.5))
        self.assertIn("one side", self.says(edge="under"))
        logo = {"icons": {"db": {"letters": "Db"}}}
        self.assertIn("small dark shape", self.says(side="badge"))
        self.assertIn("small dark shape", self.says(side="badge", logos="none", **logo))
        self.assertNotIn("small dark shape", self.says(side="badge", **logo))
        grey = {"page": "#F5F5F5", "zone": "#E8E8E8", "box": "#FFFFFF"}
        self.assertIn("grey", self.says(day=grey))
        self.assertNotIn("grey", self.says(day=grey, fills=["#FFFFFF", "#DDE3F4"]))


class Brand(unittest.TestCase):
    def test_what_a_project_already_looks_like(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "assets").mkdir()
            (folder / "node_modules" / "x").mkdir(parents=True)
            (folder / "assets" / "logo.svg").write_text(SAIL)
            (folder / "assets" / "boat.svg").write_text(SAIL)
            (folder / "node_modules" / "x" / "logo.svg").write_text(SAIL)
            (folder / "package.json").write_text(
                '{"dependencies": {"some-icons": "1", "left": "1"}}'
            )
            (folder / "app.css").write_text(
                ":root { --brand: #1f55d6; --on-brand: #fff; }\na { color: #0070f3 }\n"
                "p { font-family: Karla, serif; }"
            )
            found = brand(folder)
        self.assertEqual(found["Logos and pictures"], ["assets/logo.svg", "assets/boat.svg"])
        self.assertEqual(found["Icon packages"], ["some-icons (package.json)"])
        self.assertEqual(found["Colours"], ["#1F55D6: --brand in app.css:1"])
        self.assertEqual(found["Colours without a name"], ["#0070F3: 1x in the styles"])
        self.assertEqual(found["Fonts"], ["Karla, serif"])


class Native(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        Path("icons").mkdir()
        Path("icons/sail.svg").write_text(SAIL)
        icon = {"file": "icons/sail.svg", "from": "sail.example", "rule": "with a credit"}
        known = {
            "sail": {**icon, "credit": "Sail logo by Sail Ltd, CC BY 4.0"},
            "quick": {"letters": "Qk", "rule": "No rule found", "ask": True},
            "north": {"letters": "Nd", "rule": "The owner keeps the logo"},
        }
        Path("icons/icons.json").write_text(json.dumps({"icons": known}))
        self.data = {
            "format": 1,
            "title": "Boats",
            "look": {"icons": {"wave": "M3 12h18"}},
            "parts": {
                "a": {"name": "A", "icon": "sail", "icons": ["wave"]},
                "b": {"name": "B", "icon": "quick"},
                "c": {"name": "C", "icon": "north"},
            },
            "links": {"a > b": "go", "a > c": ""},
            "runs": {"r": {"name": "It goes", "steps": [{"on": "a > b", "say": "Go."}]}},
        }

    def draw(self, **look):
        self.data["look"] = {**LOOK, **self.data["look"], **look}
        Path("boats.json").write_text(json.dumps(self.data))
        return run("make", "boats.json")

    def test_the_credit_is_in_every_picture_and_the_logo_is_unchanged(self):
        code, said = self.draw()
        self.assertEqual(code, 0, said)
        self.assertIn("Their owners decide, so ask the user once: quick.", said)
        self.assertIn("Letters in place of a logo: north (The owner keeps the logo).", said)
        for more in ((), ("--view", "steps"), ("--view", "lanes")):
            run("export", "boats.html", "svg", "-o", "out.svg", *more)
            svg = Path("out.svg").read_text()
            # The lanes have no icons, so there is nobody to thank.
            self.assertEqual("Sail logo by Sail Ltd" in svg, "lanes" not in more)
        copy = base64.b64encode(SAIL.encode()).decode()
        self.assertIn(copy, Path("boats.html").read_text())

    def test_one_style_for_all_shows_the_line_icon_and_no_credit(self):
        self.draw(logos="none")
        run("export", "boats.html", "svg", "-o", "out.svg")
        svg = Path("out.svg").read_text()
        self.assertNotIn("<image", svg)
        self.assertNotIn("Sail logo", svg)
        self.assertIn("M3 12h18", svg)

    def test_a_logo_can_be_the_sign(self):
        code, said = self.draw(sign={"icon": "sail"}, logos="none")
        self.assertEqual(code, 0, said)
        run("export", "boats.html", "svg", "--view", "lanes", "-o", "out.svg")
        svg = Path("out.svg").read_text()
        self.assertRegex(svg, r'<image class="sign"[^>]*width="48" height="24.2"')
        self.assertIn("Sail logo by Sail Ltd", svg)


class Shipped(unittest.TestCase):
    def test_no_product_and_no_theme_list_travels_with_the_skill(self):
        text = "".join(
            path.read_text(encoding="utf-8")
            for path in (ROOT / "skills" / "sketchif").rglob("*")
            if path.suffix in (".py", ".js", ".md")
        ).lower()
        for name in ("fastapi", "angular", "next.js", "jquery", "laravel", "vue.js", "spring boot"):
            self.assertNotIn(name, text)


if __name__ == "__main__":
    unittest.main()


class ManyLooksTest(unittest.TestCase):
    """People choose how many looks they want."""

    def test_five_and_nine_looks_stand_in_rows_of_three(self):
        from engine.choice import MOST, board, options
        from engine.compose import compose
        from engine.model import build

        data = json.loads(
            (Path(__file__).parents[2] / "examples" / "jitsi.json").read_text("utf-8")
        )
        for many in (4, 5, 9, 12):
            looks = {f"n{n}": {**data["look"], "name": f"Look {n}"} for n in range(1, many)}
            drawing = build({**data, "looks": looks})
            shown = min(many, MOST)
            self.assertEqual(len(options(drawing)), shown)
            svg = board(drawing, compose(drawing))
            self.assertIn(f"{shown} looks for", svg)
            self.assertIn(f"{shown}. Look {shown - 1}", svg)
