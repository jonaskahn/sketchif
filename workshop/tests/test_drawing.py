# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import os
import re
import unittest
import xml.etree.ElementTree as xml
from itertools import pairwise
from unittest import mock

from engine.check import notes, problems
from engine.colour import apart, contrast
from engine.compose import LONGEST_GAP, compose
from engine.dress import SIDE
from engine.look import BASE, full_look, letters_of, look_problems, looks_problems
from engine.measure import crossings
from engine.model import build
from engine.paint import paint
from engine.picture import as_copy
from engine.place import UNIT, Box
from engine.runs import answers, main_run, numbers, touches, walk
from engine.taste import habits, look_notes
from tests.support import LOOK, drawing, example, random_system

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:24").split(":"))


class RandomSystems(unittest.TestCase):
    """`make test.wide` checks more of them."""

    def test_nothing_is_covered_crossed_out_or_lost(self):
        for seed in range(FIRST, LAST):
            drawing = build(random_system(seed))
            self.assertEqual(problems(drawing, compose(drawing)), [], f"system {seed}")

    def test_two_real_sized_drawings_stay_calm(self):
        for name, most in (("platform", 4), ("bank", 3)):
            data = build(drawing(name))
            sheet = compose(data)
            self.assertEqual(problems(data, sheet), [], name)
            self.assertLessEqual(len(crossings(sheet.lines)), most, name)
            self.assertEqual(sheet.keys, {}, name)

    def test_an_added_part_leaves_the_old_ones_alone(self):
        for seed in range(FIRST, min(LAST, FIRST + 8)):
            data = random_system(seed)
            before = compose(build(data)).boxes
            data["places"] = {id_: [box.x, box.y] for id_, box in before.items()}
            data["parts"]["new"] = {"name": "Cache", "is": "store"}
            data["links"]["p1 > new"] = "reads"
            drawing = build(data)
            sheet = compose(drawing)
            self.assertEqual({id_: sheet.boxes[id_] for id_ in before}, before)
            self.assertEqual(problems(drawing, sheet), [])


class Calm(unittest.TestCase):
    def test_no_empty_stripe_is_left(self):
        sheet = compose(build(random_system(7)))
        for side, end in (("x", "right"), ("y", "bottom")):
            axis = 0 if side == "x" else 1
            shapes = [*sheet.boxes.values(), *sheet.borders.values()]
            busy = sorted((getattr(b, side), getattr(b, end)) for b in shapes)
            busy += [
                (a[axis], b[axis])
                for line in sheet.lines.values()
                for a, b in pairwise(line)
                if a[axis] == b[axis]
            ]
            reached = min(busy)[0]
            for low, high in sorted(busy):
                self.assertLessEqual(low - reached, (LONGEST_GAP + 1) * UNIT)
                reached = max(reached, high)

    def test_the_run_starts_on_the_left(self):
        parts = {id_: id_ for id_ in "abcde"}
        links = {"b > a": "", "c > b": "", "d > c": "", "e > d": ""}
        steps = [{"on": "e > d", "say": "starts"}]
        data = {"parts": parts, "links": links, "runs": {"r": {"steps": steps}}}
        boxes = compose(build(data)).boxes
        middle = sum(box.middle[0] for box in boxes.values()) / len(boxes)
        self.assertLessEqual(boxes["e"].middle[0], middle)


class Words(unittest.TestCase):
    def test_words_without_room_stand_below(self):
        data = {
            "parts": {"a": "A", "b": "B"},
            "links": {"a > b": "a very long text for such a short arrow"},
            "places": {"a": [0, 0, "you"], "b": [252, 0, "you"]},
        }
        drawing = build(data)
        sheet = compose(drawing)
        self.assertEqual(sheet.keys, {"a > b": "A"})
        self.assertEqual(problems(drawing, sheet), [])
        self.assertIn(">A: a very long text", paint(drawing, sheet, full_look(LOOK)))

    def test_no_room_even_for_a_letter(self):
        drawing = build({"parts": {"a": "One", "b": "Two"}, "links": {"a > b": "asks"}})
        sheet = compose(drawing)
        sheet.labels, sheet.keys = {}, {"a > b": ""}
        self.assertEqual(problems(drawing, sheet), [])
        self.assertIn(">One to Two: asks", paint(drawing, sheet, full_look(LOOK)))


class OneFact(unittest.TestCase):
    def drawn(self, facts, show="Owner"):
        drawing = build({"show": show, "parts": {"a": {"name": "A", "facts": facts}}})
        sheet = compose(drawing)
        self.assertEqual(problems(drawing, sheet), [])
        return paint(drawing, sheet, full_look(LOOK)), notes(drawing, sheet)

    def test_it_stands_on_the_box(self):
        self.assertIn(">Shop team<", self.drawn({"Owner": "Shop team"})[0])

    def test_a_gap_is_red(self):
        svg = self.drawn({"Owner": None})[0]
        self.assertRegex(svg, f'fill="{LOOK["day"]["signal"]}">Owner not known<')

    def test_a_long_fact_is_cut_after_two_lines(self):
        svg = self.drawn(
            {"Owner": "the team that looks after every small part of the shop and all of its data"}
        )[0]
        self.assertEqual(len(re.findall(r'font-weight="600"[^>]*>[^<]+<', svg)), 2)
        self.assertIn("…<", svg)

    def test_a_fact_that_nobody_has(self):
        self.assertIn("no part has that fact", " ".join(self.drawn({"Owner": "x"}, "Cost")[1]))


class Loud(unittest.TestCase):
    def said(self, count, steps, **look):
        links = {f"a > p{n}": "asks" for n in range(count)}
        data = {
            "parts": {"a": "A", **{f"p{n}": f"P{n}" for n in range(count)}},
            "links": links,
            "runs": {
                "day": {
                    "name": "A day",
                    "steps": [{"on": k, "say": "It asks."} for k in [*links][:steps]],
                }
            },
            "look": {**LOOK, **look},
        }
        drawing = build(data)
        return " ".join(notes(drawing, compose(drawing)))

    def test_when_every_arrow_is_the_main_run(self):
        self.assertIn('Every arrow belongs to "A day"', self.said(6, 6))
        self.assertNotIn("Every arrow", self.said(6, 5))
        self.assertNotIn("Every arrow", self.said(5, 5))

    def test_a_font_that_most_people_do_not_have(self):
        self.assertIn("don't have Source Sans 3, so", self.said(1, 1))
        self.assertNotIn("don't have", self.said(1, 1, font="Georgia, serif"))


class Tall(unittest.TestCase):
    def test_a_tall_drawing_is_narrower(self):
        for seed in (3, 11, 14):
            data = random_system(seed)
            wide = compose(build(data)).frame
            drawing = build({**data, "shape": "tall"})
            tall = compose(drawing)
            self.assertEqual(problems(drawing, tall), [])
            self.assertLess(tall.frame.w, wide.w, seed)
            self.assertGreater(tall.frame.h, tall.frame.w, seed)

    def test_the_main_run_starts_near_the_top(self):
        for name, first in (("bank", "app"), ("platform", "web")):
            data = drawing(name)
            data["shape"] = "tall"
            boxes = compose(build(data)).boxes
            below = [id_ for id_, box in boxes.items() if box.y > boxes[first].y]
            self.assertGreater(len(below), len(boxes) / 2, name)


class Groups(unittest.TestCase):
    def test_many_groups_inside_each_other(self):
        groups = {f"g{i}": {"name": f"Level {i}", "in": f"g{i - 1}"} for i in range(1, 7)}
        data = {
            "groups": {"g0": "Level 0", **groups},
            "parts": {"a": {"name": "A", "in": "g6"}, "b": {"name": "B", "in": "g3"}, "c": "C"},
            "links": {"a > b": "asks", "c > a": "reads", "b > c": "writes"},
        }
        drawing = build(data)
        self.assertEqual(problems(drawing, compose(drawing)), [])


class Svg(unittest.TestCase):
    def test_words_cannot_break_out(self):
        nasty = '<script>alert("x")</script>&'
        drawing = build(
            {"title": nasty, "parts": {"a": nasty, "b": "B"}, "links": {"a > b": nasty}}
        )
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        self.assertNotIn("<script", svg)
        xml.fromstring(svg)

    def test_every_part_and_link_can_be_found(self):
        data = random_system(3)
        drawing = build(data)
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        self.assertEqual(set(re.findall(r'data-part="([^"]+)"', svg)), set(data["parts"]))
        self.assertEqual(len(re.findall(r'class="link"', svg)), len(data["links"]))


class MainRun(unittest.TestCase):
    def setUp(self):
        steps = [
            {"on": "a > b", "say": "asks"},
            {"on": "b > c", "say": "saves"},
            {"on": "b", "say": "thinks"},
            {"on": "a < b", "say": "answers"},
        ]
        self.drawing = build(
            {
                "parts": {id_: id_.upper() for id_ in "abcd"},
                "links": {"a > b": "HTTPS", "b > c": "", "b > d": "SQL"},
                "runs": {"first": {"steps": steps}, "second": {"steps": [steps[0]]}},
            }
        )
        self.svg = paint(self.drawing, compose(self.drawing), full_look(LOOK))

    def shown(self, link):
        group = re.search(rf'class="label" data-link="{link}">(.*?</g>)</g>', self.svg)[1]
        return re.findall(r">([^<]+)</text>", group)

    def test_the_numbers_are_the_steps(self):
        self.assertEqual(numbers(self.drawing), {"a > b": ["1", "4"], "b > c": ["2"]})
        self.assertEqual(self.shown("a &gt; b")[:2], ["1", "4"])
        self.assertEqual(self.shown("b &gt; c"), ["2"])

    def test_only_its_arrows_are_red(self):
        red = re.findall(r'class="link main" data-link="([^"]+)"', self.svg)
        self.assertEqual(set(red), {"a &gt; b", "b &gt; c"})


class Fates(unittest.TestCase):
    def test_the_marks_agree_with_the_simulation(self):
        drawing = build(example("shop"))
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        run = main_run(drawing)
        shown = {
            id_: re.search(r'class="fate ([a-z-]+)"', body)
            for id_, body in re.findall(r'data-part="(\w+)">(.*?)(?=<g class="part"|$)', svg)
        }
        self.assertEqual(set(shown), set(drawing.parts))
        for id_, mark in shown.items():
            result = walk(run, drawing, {id_}).result.replace(" ", "-")
            if id_ == touches(run.steps[0], drawing)[0]:
                self.assertIsNone(mark, "It's clear that nothing begins without it.")
            else:
                self.assertEqual(mark[1] if mark else "works", result, id_)


class Marks(unittest.TestCase):
    def test_no_mark_stands_on_the_name_of_a_group(self):
        data = example("shop")
        data["groups"] = {"all": "Everything that belongs to the shop and to nobody else at all"}
        data["parts"] = {
            k: {**(p if isinstance(p, dict) else {"name": p}), "in": "all"}
            for k, p in data["parts"].items()
        }
        drawing = build(data)
        sheet = compose(drawing)
        self.assertEqual(problems(drawing, sheet), [])
        with mock.patch("engine.place.TITLE_TOP", 20):
            self.assertIn("covers the name of", " ".join(problems(drawing, sheet)))


class Explained(unittest.TestCase):
    def test_an_answer_has_a_smaller_head_of_the_same_shape(self):
        links = {"a > b": {"name": "asks", "answer": "yes"}, "b > c": "tells"}
        drawing = build({"parts": {"a": "A", "b": "B", "c": "C"}, "links": links})
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        self.assertEqual(svg.count('class="head"'), 2)
        self.assertEqual(svg.count('class="tail"'), 1)
        sizes = {}
        for name, way in re.findall(r'class="(head|tail)" d="([^"]+)"', svg):
            spots = [float(n) for n in re.findall(r"-?[\d.]+", way)]
            across, down = spots[::2], spots[1::2]
            sizes[name] = max(across) - min(across), max(down) - min(down)
        for small, big in zip(sizes["tail"], sizes["head"], strict=True):
            self.assertAlmostEqual(small / big, 0.6, places=2)

    def legend(self, data):
        drawing = build(data)
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        return re.findall(
            r">([^<]+)</text>", re.search(r'class="legend">(.*?)</g><g class="groups"', svg)[1]
        )

    def test_the_shapes_of_the_roles_are_named(self):
        def said(**look):
            drawing = build({"parts": parts, "look": {**LOOK, "icons": {"box": "M4 4h16"}, **look}})
            svg = paint(drawing, compose(drawing), full_look(drawing.look))
            return " / ".join(re.findall(r'<g class="role">.*?>([^<]+)</text></g>', svg))

        parts = {
            "a": {"name": "A", "is": "store", "icon": "box"},
            "b": {"name": "B", "is": "queue"},
            "c": {"name": "C", "is": "door", "icon": "box"},
        }
        self.assertEqual(said(), "passes things on / keeps things")
        self.assertEqual(said(side="badge"), "passes things on")
        self.assertEqual(said(side="none"), "")

    def test_a_simple_drawing_needs_no_legend(self):
        self.assertEqual(self.legend({"parts": {"a": "A", "b": "B"}, "links": {"a > b": "x"}}), [])

    def test_only_what_is_used(self):
        said = " / ".join(self.legend(example("shop")))
        for words in ("A customer orders", "doesn't wait", "not ours", "nobody has said"):
            self.assertIn(words.replace("'", "&#x27;"), said)
        said = " / ".join(self.legend({"parts": {"a": {"name": "A", "outside": True}}}))
        self.assertEqual(said, "not ours")

    def test_the_file_has_the_title_and_the_page_keeps_it_for_later(self):
        drawing = build(example("shop"))
        sheet, look = compose(drawing), full_look(LOOK)
        self.assertIn(">Online shop</text>", paint(drawing, sheet, look))
        self.assertIn('class="title" display="none"', paint(drawing, sheet, look, look["day"]))


class Shapes(unittest.TestCase):
    def test_a_group_inside_a_group_can_be_seen(self):
        groups = {"out": "Outer", "in": {"name": "Inner", "in": "out"}}
        drawing = build({"groups": groups, "parts": {"a": {"name": "A", "in": "in"}}})
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        fills = re.findall(r'class="group"[^>]*><rect [^>]*fill="([^"]+)"', svg)
        self.assertEqual(len(set(fills)), 2)

    def test_the_words_on_a_dark_box_are_light(self):
        drawing = build({"parts": {"a": {"name": "Orders", "is": "store"}}})
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        self.assertRegex(svg, f'fill="{LOOK["day"]["page"]}">Orders<')


class Letters(unittest.TestCase):
    def drawn(self, **icons):
        parts = {name: {"name": name, "icon": name} for name in icons}
        drawing = build({"parts": parts, "look": {**LOOK, "icons": icons}})
        sheet = compose(drawing)
        return paint(drawing, sheet, full_look(drawing.look)), problems(drawing, sheet)

    def test_a_product_gets_its_letters_and_keeps_its_role(self):
        svg, found = self.drawn(redis={"letters": "Re"})
        self.assertEqual(found, [])
        self.assertIn(">Re</text>", svg)
        self.assertIn('class="mark"', svg)

    def test_no_letters_yet_means_the_start_of_the_name(self):
        self.assertEqual(letters_of("spring-boot", {}), "Sb")
        self.assertEqual(letters_of("kafka", {}), "Ka")

    def test_the_same_letters_for_two_products(self):
        found = self.drawn(redis={"letters": "Re"}, react={"letters": "Re"})[1]
        self.assertEqual(found, ['"redis" and "react" both show Re. Change one.'])

    def test_a_logo_has_no_letters_to_mix_up(self):
        logo = {
            "copy": as_copy(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"/>'),
            "from": "us",
            "rule": "ours",
        }
        self.assertEqual(
            self.drawn(redis={**logo, "letters": "Re"}, react={"letters": "Re"})[1], []
        )

    def test_letters_are_only_letters(self):
        self.assertTrue(self.drawn(x={"letters": "<b>"})[1])
        self.assertTrue(self.drawn(x={"letters": "Long"})[1])


class Look(unittest.TestCase):
    def looks(self, look):
        drawing = build({"parts": {"a": "A"}, "look": {**LOOK, **look}})
        return problems(drawing, compose(drawing))

    def test_the_look_of_the_tests_is_readable(self):
        self.assertEqual(self.looks({}), [])

    def test_weak_contrast_is_found(self):
        self.assertTrue(self.looks({"day": {**LOOK["day"], "ink": "#BBBBBB"}}))

    def test_every_group_colour_is_readable(self):
        for count in range(1, 9):
            look = full_look({**LOOK, "colour": "group"}, range(count))
            for time in ("day", "night"):
                ink = look[time]
                self.assertEqual(len({ink[f"tile{n}"] for n in range(count)}), count)
                for n in range(count):
                    self.assertGreater(contrast(ink["ink"], ink[f"zone{n}"]), 4.5)
                    self.assertGreater(contrast(ink["quiet"], ink[f"zone{n}"]), 4.5)
                    self.assertGreater(contrast(ink["page"], ink[f"tile{n}"]), 4.5)
                    self.assertGreater(contrast(ink["pale"], ink[f"tile{n}"]), 4.5)

    def test_the_main_run_is_clear_for_colour_blind_eyes(self):
        self.assertEqual(look_notes(full_look(LOOK)), [])
        green = {"signal": "#A02020", "line": "#2F6B2F"}
        look = {**LOOK, "name": "Garden", "from": ["leaf", "soil"], "day": {**LOOK["day"], **green}}
        self.assertEqual(self.looks(look), [])
        (said,) = look_notes(full_look(look))
        self.assertIn("Garden: by day, colour-blind people", said)
        drawing = build({"parts": {"a": "A"}, "look": look})
        self.assertIn(said, notes(drawing, compose(drawing)))

    def test_what_an_ai_does_by_habit_is_said(self):
        def said(**look):
            day = {**LOOK["day"], **look.pop("day", {})}
            return " ".join(habits(full_look({**LOOK, "line": 1, **look, "day": day})))

        page = {"page": "#0A0A0C", "zone": "#121216", "box": "#17171C", "ink": "#F2F2F2"}
        page |= {"quiet": "#B5B5B5", "line": "#9A9A9A", "signal": "#39FF14"}
        self.assertEqual(said(day={"signal": "#0B6BCB"}, font="Futura, sans-serif"), "")
        self.assertEqual(list(habits(full_look(LOOK))), [])
        self.assertIn("no real things", said(font="Georgia", **{"from": ["sea"]}))
        self.assertIn("violet", said(day={"signal": "#6D28D9"}))
        clay = {"page": "#F6F0E4", "signal": "#B5532F"}
        self.assertIn("cream", said(day=clay, font="Georgia, serif"))
        self.assertIn("cream", said(day=clay, font="Arial, sans-serif"))
        self.assertNotIn("cream", said(day={**clay, "signal": "#1F55A0"}))
        self.assertIn("neon", said(day=page))
        self.assertIn("Poppins is", said(font="'Poppins', sans-serif"))

    def test_every_look_of_a_drawing_is_checked(self):
        weak = {**LOOK, "day": {**LOOK["day"], "ink": "#BBBBBB"}}
        data = {"parts": {"a": "A"}, "look": LOOK, "looks": {"fog": weak}}
        (line, *_) = looks_problems(build(data))
        self.assertTrue(line.startswith('Look "fog": day: ink on page'))

    def test_a_grey_printer_is_asked_about(self):
        ink = {**LOOK["day"], "signal": "#0B62C4", "line": "#5C6670"}
        look = {**LOOK, "day": ink}
        for where, count in (("print", 1), ("desk", 0)):
            drawing = build({"parts": {"a": "A"}, "look": look, "audience": {"where": where}})
            said = [line for line in notes(drawing, compose(drawing)) if "grey printer" in line]
            self.assertEqual(len(said), count)

    def test_grey_is_only_light_and_dark(self):
        self.assertAlmostEqual(apart("#000000", "#FFFFFF", "grey"), 100, places=1)
        self.assertLess(apart("#D0021B", "#6E6E6E", "grey"), 15)

    def test_a_look_cannot_carry_code(self):
        self.assertTrue(self.looks({"font": 'x"><script>'}))
        self.assertTrue(self.looks({"icons": {"db": 'M0 0"/><script>'}}))
        self.assertTrue(self.looks({"day": {"page": "red;}"}}))
        for bad in (
            {"sign": [["ink", 'M0 0"/><script>']]},
            {"sign": [["url(x)", "M0 0h9"]]},
            {"rider": {"path": "M0 0", "turn": "x()"}},
            {"paper": {"size": "9;", "path": "M0 0h9", "wide": 1, "strong": 0.1}},
            {"font": {"title": "a", "text": "b;}"}},
            {"groups": ["red"]},
            {"edge": "x"},
            {"pace": "fast"},
        ):
            self.assertTrue(look_problems({**LOOK, **bad}), bad)

    def test_a_sign_stays_on_its_grid(self):
        self.assertEqual(look_problems({**LOOK, "sign": [["ink", "M0 0h48v48z"]]}), [])
        self.assertIn("48 by 48", look_problems({**LOOK, "sign": [["ink", "M0 0h49v48z"]]})[0])

    def test_a_short_look_still_works(self):
        few = {name: LOOK["day"][name] for name in ("page", "ink", "signal")}
        look = full_look({"font": "Georgia, serif", "day": few})
        self.assertEqual(look["font"], {"title": "Georgia, serif", "text": "Georgia, serif"})
        self.assertEqual((look["name"], look["from"], look["sign"]), ("Own look", [], []))
        self.assertEqual({name: look["day"][name] for name in few}, few)

    def test_the_other_colours_follow_from_three(self):
        papers = (("#EDF2F4", "#22323D", "#1F62A8"), ("#FFFFFF", "#000000", "#B00020"))
        papers += (("#141D23", "#E6EEF2", "#7DB7F0"), ("#F2E3C6", "#4A2E12", "#0A6B4F"))
        for page, ink, signal in papers:
            look = {**LOOK, "day": {"page": page, "ink": ink, "signal": signal}}
            look.pop("night")
            self.assertEqual(look_problems(look), [], page)
            night = full_look(look)["night"]
            self.assertGreater(contrast(night["page"], "#FFFFFF"), 12, page)

    def test_a_drawing_without_a_look_is_told_to_make_one(self):
        for look in ({}, {"icons": {}}, {"sign": LOOK["sign"]}):
            self.assertIn("from its own context", look_problems(look)[0])
        day = {"page": "#EDF2F4", "ink": "#22323D"}
        self.assertIn("no signal by day", look_problems({"day": day})[0])

    def test_no_colour_font_or_sign_comes_from_the_skill(self):
        few = {name: LOOK["day"][name] for name in ("page", "ink", "signal")}
        self.assertIn(
            "no title font and no sign and no running icon",
            " ".join(habits(full_look({"day": few}))),
        )
        self.assertFalse({"day", "night", "font", "name", "from"} & set(BASE))

    def test_own_group_colours_stay_readable(self):
        look = full_look({**LOOK, "groups": ["#FFE100", "#101010"]}, range(3))
        for time in ("day", "night"):
            ink = look[time]
            self.assertEqual(ink["tile0"], ink["tile2"])
            for n in range(3):
                self.assertGreater(contrast(ink["quiet"], ink[f"zone{n}"]), 4.5)
                self.assertGreater(contrast(ink["page"], ink[f"tile{n}"]), 4.5)

    def test_a_file_wears_the_whole_look(self):
        look = {
            **LOOK,
            "font": {"title": "Georgia, serif", "text": "Arial"},
            "sign": [["signal", "M4 4h40v40z"]],
            "paper": {"size": 30, "path": "M0 15h30", "wide": 1, "strong": 0.1},
        }
        drawing, spots = build(example("shop")), {}
        for edge in ("line", "double", "block"):
            sheet = compose(drawing)
            svg = paint(drawing, sheet, full_look({**look, "edge": edge}))
            xml.fromstring(svg)
            self.assertIn('fill="url(#map-paper)"', svg)
            self.assertIn('<g class="sign"', svg)
            self.assertRegex(svg, r'font-family="Georgia, serif">Online shop<')
            spots[edge] = re.findall(r'class="box" x="(\d+)" y="(\d+)"', svg)
        self.assertEqual(spots["line"], spots["double"])
        self.assertEqual(spots["line"], spots["block"])

    def test_no_arrow_head_hides_under_a_box(self):
        places = {"a": [0, 0], "b": [0, 240], "out": [240, 0]}
        links = {"a > b": {"answer": "yes"}, "b > a": "tells", "b > out": "asks"}
        parts = {"a": "A", "b": "B", "out": {"name": "Out", "outside": True}}
        drawing = build({"parts": parts, "links": links, "places": places})
        sheet = compose(drawing)
        for look, side in (({}, 0), ({"edge": "block"}, SIDE)):
            svg, seen = paint(drawing, sheet, full_look({**LOOK, **look})), []
            for key, inside in re.findall(r'data-link="([^"]+)">(.*?)</g>', svg):
                ends = dict(zip(("tail", "head"), key.split(" &gt; "), strict=True))
                for name, tip, base in re.findall(
                    r'"(head|tail)" d="M\S+ (\S+)L\S+ ([^L]+)L', inside
                ):
                    box = sheet.boxes[ends[name]]
                    if float(base) > float(tip) and float(tip) >= box.bottom:
                        seen.append((ends[name], float(tip) - box.bottom))
            self.assertEqual(sorted(seen), [("a", side), ("a", side), ("out", 0)])

    def test_words_leave_the_head_of_an_answer_free(self):
        drawing = build(example("shop"))
        sheet = compose(drawing)
        self.assertIn("app > api", sheet.labels)
        for key in answers(drawing) & set(sheet.labels):
            (x, y), words = sheet.lines[key][0], sheet.labels[key]
            near = Box(x - 5, y - 5, 10, 10)
            self.assertFalse(near.grow(4).hits(words), key)


if __name__ == "__main__":
    unittest.main()
