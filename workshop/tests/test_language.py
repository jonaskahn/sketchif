# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The words of a drawing and its page follow the language of the drawing."""

import re
import unittest

from engine.model import DrawingError, build
from engine.rules import RULES, plain_json
from engine.words import FILES, WORDS, grouped, language, listed, plural, say, speaking
from tests.support import example


def places(words):
    """The names in {}, in all the forms of a word."""
    return set(re.findall(r"\{(\w+)\}", str(words)))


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
        for name, own in self._languages():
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
        for name, own in self._languages():
            with speaking(name):
                asked = {plural(n) for n in (*range(120), 1.5)}
            for key, words in own.items():
                if isinstance(words, dict) and key != "look_words":
                    self.assertIn("other", words, f"{name}: {key}")
                    self.assertLessEqual(set(words), asked, f"{name}: {key}")
                    bare = {form for form, said in words.items() if "{n}" not in said}
                    self.assertLessEqual(bare, {"zero", "one", "two"}, f"{name}: {key}")

    def test_the_first_lines_say_how_a_language_is_written(self):
        for name, own in self._languages():
            self.assertEqual(own["language"], name)
            self.assertIn(own["direction"], ("ltr", "rtl"))
            self.assertIsInstance(own["read"], bool)
            self.assertEqual(len(own["plan_months"].split()), 12, name)

    def test_no_word_is_left_in_english(self):
        """A word that is the same in both languages has to stand here."""
        same = {
            "vi": {" ms"},
            "de": {" ms", " s", " min", " h", "in ", "In ", " in ", " (in )", "Zoom", "Pause"},
        }
        for name, own in self._languages():
            english = {**WORDS, **RULES["says"], "language": "", "direction": ""}
            alike = {str(own[key]) for key in own if own[key] == english[key]}
            alike = {re.sub(r"\{\w+\}", "", words) for words in alike - {"True", "False"}}
            alike = {words for words in alike if re.search(r"[A-Za-z]", words)}
            self.assertLessEqual(alike, same.get(name, set()), name)

    def _languages(self):
        for name, path in FILES.items():
            if name != "en":
                yield name, plain_json(path)


if __name__ == "__main__":
    unittest.main()
