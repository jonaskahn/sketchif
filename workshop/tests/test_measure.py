# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine.measure import crossings, unrest
from engine.place import Box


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


class Unrest(unittest.TestCase):
    def test_a_crossing_a_corner_and_a_bigger_page_all_cost_something(self):
        page = Box(0, 0, 600, 400)
        calm = {"a": [(0, 50), (100, 50)], "b": [(0, 90), (100, 90)]}
        crossed = {"a": [(0, 50), (100, 50)], "b": [(40, 0), (40, 100)]}
        bent = {"a": [(0, 50), (100, 50)], "b": [(0, 90), (50, 90), (50, 140)]}
        self.assertLess(unrest(calm, page), unrest(bent, page))
        self.assertLess(unrest(bent, page), unrest(crossed, page))
        self.assertLess(unrest(calm, page), unrest(calm, Box(0, 0, 1800, 1200)))


if __name__ == "__main__":
    unittest.main()
