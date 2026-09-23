# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine.measure import crossings


class Crossings(unittest.TestCase):
    def test_a_real_crossing(self):
        lines = {"a": [(0, 50), (100, 50)], "b": [(40, 0), (40, 90)]}
        self.assertEqual(crossings(lines), [("a", "b", (40, 50))])

    def test_two_crossings_of_the_same_arrows(self):
        lines = {"a": [(0, 50), (100, 50)], "b": [(20, 0), (20, 90), (60, 90), (60, 0)]}
        self.assertEqual({at for _, _, at in crossings(lines)}, {(20, 50), (60, 50)})

    def test_arrows_that_only_touch_or_run_side_by_side(self):
        lines = {
            "a": [(0, 50), (100, 50)],
            "touches": [(40, 0), (40, 50)],
            "beside": [(0, 60), (100, 60)],
            "past": [(120, 0), (120, 90)],
        }
        self.assertEqual(crossings(lines), [])


if __name__ == "__main__":
    unittest.main()
