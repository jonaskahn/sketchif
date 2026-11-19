# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine.text import width, wrap


class Text(unittest.TestCase):
    def test_vietnamese_marks_add_no_width(self):
        self.assertEqual(width("đơn hàng"[1:], 14), width("on hang", 14))

    def test_japanese_is_wide(self):
        self.assertGreater(width("注文", 14), 28)

    def test_every_python_finds_the_same_width(self):
        for text in ("Support site", "Payment service for very large customers", "staff directory"):
            self.assertEqual(width(text, 1), round(width(text, 1), 2))

    def test_every_line_fits(self):
        for text in (
            "Payment service for very large customers",
            "Donaudampfschifffahrtsgesellschaft",
            "注文を保存するデータベース",
        ):
            for line in wrap(text, 14, 120):
                self.assertLessEqual(width(line, 14), 120)

    def test_nothing_is_lost(self):
        self.assertEqual(
            "".join(wrap("Donaudampfschifffahrtsgesellschaft", 14, 90)),
            "Donaudampfschifffahrtsgesellschaft",
        )

    def test_a_japanese_line_never_begins_or_ends_with_the_wrong_sign(self):
        text = "お客様が「注文番号」を送信すると、サービス（本番）が受け取ります。"
        for limit in range(60, 260, 7):
            lines = wrap(text, 15, limit)
            self.assertEqual("".join(lines), text)
            for line in lines:
                self.assertLessEqual(width(line, 15), limit)
                self.assertNotIn(line[0], "、。」）ー")
            for line in lines[:-1]:
                self.assertNotIn(line[-1], "「（")

    def test_words_with_spaces_stay_whole(self):
        self.assertEqual(wrap("API v2 注文を保存する", 14, 120), ["API v2 注文を保", "存する"])

    def test_empty(self):
        self.assertEqual(wrap("", 14, 100), [""])


if __name__ == "__main__":
    unittest.main()
