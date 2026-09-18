# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "skills" / "sketchif" / "scripts"))

from engine.text import width, wrap


class Text(unittest.TestCase):
    def test_vietnamese_marks_add_no_width(self):
        self.assertEqual(width("đơn hàng"[1:], 14), width("on hang", 14))

    def test_japanese_is_wide(self):
        self.assertGreater(width("注文", 14), 28)

    def test_every_line_fits(self):
        for text in ("Payment service for very large customers", "Donaudampfschifffahrtsgesellschaft", "注文を保存するデータベース"):
            for line in wrap(text, 14, 120):
                self.assertLessEqual(width(line, 14), 120)

    def test_nothing_is_lost(self):
        self.assertEqual("".join(wrap("Donaudampfschifffahrtsgesellschaft", 14, 90)), "Donaudampfschifffahrtsgesellschaft")

    def test_empty(self):
        self.assertEqual(wrap("", 14, 100), [""])


if __name__ == "__main__":
    unittest.main()
