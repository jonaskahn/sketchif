# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The words of a drawing and its page follow the language of the drawing."""

import json
import os
import re
import unittest
from datetime import date
from html import unescape
from xml.etree import ElementTree

from engine.check import problems
from engine.compose import compose
from engine.flow_check import sheet_problems
from engine.flow_place import sheet_of
from engine.look import full_look
from engine.mirror import line, mirrored
from engine.model import DrawingError, build
from engine.nest import levels
from engine.paint import paint
from engine.plan import day_words
from engine.rules import RULES, plain_json
from engine.runs import say_time
from engine.text import wrap
from engine.views import VIEWS, things
from engine.words import FILES, WORDS, grouped, language, listed, plural, say, speaking
from formats.drawio import to_drawio
from formats.excalidraw import to_excalidraw
from formats.mermaid import to_mermaid
from formats.page import to_page
from tests.support import LOOK, drawing, example, random_nested, random_system
from tests.test_flow import random_process
from tests.test_plan import random_plan, with_rows

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:24").split(":"))
NUMBER = re.compile(r"-?\d+\.?\d*")


def places(words):
    """The names in {}, in all the forms of a word."""
    return set(re.findall(r"\{(\w+)\}", str(words)))


def others():
    """Every language but English, with its words."""
    return [(name, plain_json(path)) for name, path in FILES.items() if name != "en"]


def in_language(data, name):
    """The drawing of this data in a language, with a look."""
    return build({**data, "look": LOOK, "language": name})


def pictures(full):
    """Every picture of a drawing and of the smaller ones inside it: {name: SVG}."""
    look, out = full_look(full.look, full.groups), {}
    for n, one in enumerate(levels(full)):
        out[f"{n} map"] = paint(one, compose(one), look)
        for view, own in VIEWS.items():
            for id_, thing in things(one, view).items():
                out[f"{n} {view} {id_}"] = own.paint(one, thing, look)
    return out


def page_of(full):
    sheets = [compose(one) for one in levels(full)]
    return to_page(full, sheets[0], sheets[1:])


def readable(text):
    """What people see or hear of a page or a picture: its words, and those of its attributes."""
    text = re.sub(r"<(style|script)\b.*?</\1>", "", text, flags=re.S)
    attributes = r'(?:aria-label|placeholder|alt|data-hint|data-more|data-note)="([^"]*)"'
    found = [*re.findall(r">([^<>]+)<", text), *re.findall(attributes, text)]
    found = {re.sub("[\u2066-\u2069]", "", unescape(one)).strip() for one in found}
    return {one for one in found if re.search(r"[^\W\d_]", one)}


class Speaking(unittest.TestCase):
    def test_a_drawing_is_english_when_nobody_says_more(self):
        drawing = build(example("shop"))
        self.assertEqual((drawing.language, language()), ("en", "en"))
        self.assertIn("en", FILES)

    def test_an_unknown_language_is_a_clear_line(self):
        for wrong in ("xx", "", None, ["vi"]):
            with self.assertRaises(DrawingError) as found:
                build({**example("shop"), "language": wrong})
            [line] = found.exception.problems
            self.assertIn(f'"language" is "{wrong}". Use one of: en', line)

    def test_a_language_ends_where_it_ends(self):
        with speaking("en"):
            with self.assertRaises(ValueError), speaking("ar"):
                raise ValueError
            self.assertEqual(language(), "en")


class Numbers(unittest.TestCase):
    def test_a_number_chooses_its_word(self):
        self.assertEqual(
            [say("time_day", n=n) for n in (1, 1.5, 2)], ["1 day", "1.5 days", "2 days"]
        )
        want = {0: "zero", 1: "one", 2: "two", 3: "few", 10: "few", 11: "many", 99: "many"}
        want |= {100: "other", 102: "other", 103: "few", 1.5: "other"}
        with speaking("ar"):
            self.assertEqual({n: plural(n) for n in want}, want)

    def test_big_numbers_and_lists_in_english(self):
        self.assertEqual([grouped(n) for n in (12, 6444, 1234567)], ["12", "6,444", "1,234,567"])
        self.assertEqual(
            (listed(["a", "b"]), listed(["a, b", "c"], long=True)), ("a, b", "a, b; c")
        )


class Files(unittest.TestCase):
    def test_every_english_word_is_a_text_or_has_forms(self):
        for key, words in WORDS.items():
            if isinstance(words, dict) and words:
                self.assertEqual(set(words), {"one", "other"}, key)

    def test_every_language_has_every_word_and_every_place(self):
        """What is wrong here is a list for a translator: the language, the word, what it lacks."""
        wrong = []
        english = {**WORDS, **RULES["says"]}
        for name, own in others():
            wrong += [f"{name}: {key} is missing" for key in english if key not in own]
            wrong += [f"{name}: {key} is no word of words.js" for key in own if key not in english]
            for key in english.keys() & own.keys():
                want, told = places(english[key]), places(own[key])
                if key.startswith("plan_") and "n" in told:  # a month can also be a number
                    want = {"n" if one == "m" else one for one in want}
                if want != told:
                    wrong.append(f"{name}: {key} has {sorted(told)}, not {sorted(want)}")
        self.assertEqual(wrong, [])

    def test_every_number_finds_its_form(self):
        """A form without the number in it is only for a number that it says itself."""
        for name, own in others():
            with speaking(name):
                asked = {plural(n) for n in (*range(120), 1.5)}
            for key, words in own.items():
                if isinstance(words, dict) and key != "look_words":
                    self.assertIn("other", words, f"{name}: {key}")
                    self.assertLessEqual(set(words), asked, f"{name}: {key}")
                    bare = {form for form, said in words.items() if "{n}" not in said}
                    self.assertLessEqual(bare, {"zero", "one", "two"}, f"{name}: {key}")

    def test_the_first_lines_say_how_a_language_is_written(self):
        for name, own in others():
            self.assertEqual(own["language"], name)
            self.assertIn(own["direction"], ("ltr", "rtl"))
            self.assertIsInstance(own["read"], bool)
            self.assertEqual(len(own["plan_months"].split()), 12, name)

    def test_no_word_is_left_in_english(self):
        """A word that is the same in both languages has to stand here."""
        same = {
            "vi": {" ms"},
            "de": {
                " ms",
                " s",
                " min",
                " h",
                "in ",
                "In ",
                " in ",
                " (in )",
                "Zoom",
                "Pause",
                "Name",
            },
        }
        for name, own in others():
            english = {**WORDS, **RULES["says"], "language": "", "direction": ""}
            alike = {str(own[key]) for key in own if own[key] == english[key]}
            alike = {re.sub(r"\{\w+\}", "", words) for words in alike - {"True", "False"}}
            alike = {words for words in alike if re.search(r"[A-Za-z]", words)}
            self.assertLessEqual(alike, same.get(name, set()), name)


DATES = {
    "en": ("4 Jan 2027", "4 Jan", "6,444", "1.5 s"),
    "vi": ("4/1/2027", "4/1", "6.444", "1,5 giây"),
    "de": ("4. Jan. 2027", "4. Jan.", "6.444", "1,5 s"),
    "ja": ("2027年1月4日", "1月4日", "6,444", "1.5秒"),
    "ar": ("4 يناير 2027", "4 يناير", "6,444", "1.5 ثانية"),
}


class Written(unittest.TestCase):
    def test_dates_and_numbers_are_written_as_people_know_them(self):
        self.assertEqual(set(DATES), set(FILES))
        for name, want in DATES.items():
            with speaking(name):
                day = date(2027, 1, 4)
                said = (day_words(day), day_words(day, False), grouped(6444), say_time(1500))
                self.assertEqual(said, want, name)

    def test_nothing_of_the_frame_is_left_in_english(self):
        """Words of the data are English here, so only whole texts of `words.js` count."""
        for name, own in others():
            english = [
                re.compile(re.sub(r"\\{\w+\\}", ".+", re.escape(words)))
                for key, said in {**WORDS, **RULES["says"]}.items()
                for words in (said.values() if isinstance(said, dict) else [said])
                if isinstance(words, str) and own[key] != said
                if re.search(r"[A-Za-z]{3}.*\s", re.sub(r"\{\w+\}", "", words))
            ]
            for data in (example("shop"), drawing("bank"), drawing("library")):
                full = in_language(data, name)
                for where, text in {"page": page_of(full), **pictures(full)}.items():
                    left = [t for t in readable(text) if any(one.fullmatch(t) for one in english)]
                    self.assertEqual(left, [], f"{name}: {data['title']}, {where}")

    def test_a_page_has_the_words_of_its_own_language_alone(self):
        pages = {name: page_of(in_language(example("shop"), name)) for name in FILES}
        for name, page in pages.items():
            for other in FILES:
                own = plain_json(FILES[other])["where_room"]
                self.assertEqual(own in page, name == other, f"{other} on a page in {name}")
            self.assertIn(f'<html lang="{name}"' + ' dir="rtl"' * (name == "ar"), page)

    def test_only_an_unread_language_says_so_and_only_on_the_page(self):
        for name in FILES:
            own, full = plain_json(FILES[name]), in_language(example("shop"), name)
            self.assertEqual("data-note=" in page_of(full), not own["read"], name)
            self.assertNotIn(own["unread"], "".join(pictures(full).values()))

    def test_every_language_goes_to_other_programs(self):
        for name in FILES:
            full = in_language(example("shop"), name)
            look = full_look(full.look, full.groups)
            ElementTree.fromstring(to_drawio(full, compose(full), look))
            json.loads(to_excalidraw(full, compose(full), look))
            self.assertIn("flowchart", to_mermaid(full, look))


class RightToLeft(unittest.TestCase):
    """The same checks as from left to right. `make test.wide` takes more systems."""

    def test_random_systems_pass_every_check(self):
        for seed in range(FIRST, LAST):
            full = build(
                {**(random_nested if seed % 4 == 3 else random_system)(seed), "language": "ar"}
            )
            for one in levels(full):
                self.assertEqual(problems(one, compose(one)), [], f"system {seed}")

    def test_random_processes_and_plans_stand_in_the_mirror(self):
        look = full_look(LOOK)
        for seed in range(FIRST, LAST):
            full = build({**random_process(seed), "look": LOOK, "language": "ar"})
            process = full.more["processes"]["p"]
            self.assertEqual(sheet_problems(sheet_of(process, full), full), [], seed)
            self._stands(VIEWS["process"].paint(full, process, look), seed)
            full = with_rows(random_plan(seed), times="you said", language="ar")
            self._stands(VIEWS["plan"].paint(full, full.more["plans"]["p"], look), seed)

    def _stands(self, svg, seed):
        """Every shape is on the paper, and the mirror of the mirror is the picture itself."""
        left, _, wide, _ = map(float, ElementTree.fromstring(svg).get("viewBox").split())
        for x, w in re.findall(r'<rect[^>]* x="([-\d.]+)"[^>]* width="([\d.]+)"', svg):
            self.assertGreaterEqual(float(x), left - 1, seed)
            self.assertLessEqual(float(x) + float(w), left + wide + 1, seed)
        with speaking("ar"):
            again = mirrored(mirrored(svg))
        for one, two in zip(NUMBER.findall(svg), NUMBER.findall(again), strict=True):
            self.assertAlmostEqual(float(one), float(two), delta=0.01)

    def test_a_full_stop_stands_at_the_end_of_its_sentence(self):
        """Also when a line begins with a Latin name. A name alone keeps its own way."""
        with speaking("ar"):
            lines = [line(one) for one in wrap("تطلب الواجهة المبلغ من PayWay.", 15, 95)]
            self.assertEqual(lines[-1], "\u2067\u200fPayWay.\u2069")
            self.assertEqual(line("\u2068Shop API\u2069."), "\u2067\u2068Shop API\u2069.\u2069")
            self.assertEqual(line("C++"), "\u2068C++\u2069")

    def test_a_run_begins_at_the_right(self):
        for name, sign in (("en", 1), ("ar", -1)):
            full = in_language(example("shop"), name)
            boxes, first = compose(full).boxes, full.links[full.runs["order"].steps[0].link]
            start, end = (boxes[id_].middle[0] for id_ in (first.start, first.end))
            self.assertGreaterEqual((end - start) * sign, 0, name)
            [svg] = [svg for key, svg in pictures(full).items() if key == "0 steps order"]
            x = [float(one) for one in re.findall(r'<circle cx="([\d.]+)"', svg)]
            self.assertEqual(x[0], (min if sign == 1 else max)(x), name)

    def test_nothing_moves_that_people_placed(self):
        for seed in range(FIRST, min(LAST, FIRST + 6)):
            data = random_system(seed)
            before = compose(build(data)).boxes
            data["places"] = {id_: [box.x, box.y] for id_, box in before.items()}
            data |= {"language": "ar"}
            after = compose(build(data)).boxes
            self.assertEqual(
                {k: (b.x, b.y) for k, b in after.items()},
                {k: (b.x, b.y) for k, b in before.items()},
            )
            data["parts"]["new"] = {"name": "Cache", "is": "store"}
            data["links"]["p1 > new"] = "reads"
            full = build(data)
            sheet = compose(full)
            self.assertEqual({id_: sheet.boxes[id_] for id_ in before}, after)
            self.assertEqual(problems(full, sheet), [])


if __name__ == "__main__":
    unittest.main()
