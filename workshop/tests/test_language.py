# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The words of a drawing and its page follow the language of the drawing."""

import unittest

from engine.model import DrawingError, build
from engine.words import FILES, WORDS, grouped, language, listed, plural, say, speaking
from tests.support import example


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


if __name__ == "__main__":
    unittest.main()
