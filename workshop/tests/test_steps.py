# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import re
import unittest
import xml.etree.ElementTree as xml

from engine.look import full_look
from engine.model import build
from engine.runs import CHANGED, STOPS, UNKNOWN, main_run, say_time
from engine.steps import paint_steps, rows
from tests.support import drawing, example


def picture(data, run=None):
    full = build(data)
    run = full.runs[run] if run else main_run(full)
    return full, run, paint_steps(full, run, full_look(full.look, full.groups))


class Rows(unittest.TestCase):
    def test_a_row_for_each_step(self):
        shop = build(example("shop"))
        table = rows(shop, main_run(shop))
        self.assertEqual([row.number for row in table], [1, 2, 3, 4, 5])
        self.assertEqual((table[0].start, table[0].end), ("app", "api"))
        self.assertEqual((table[4].start, table[4].end), ("api", "app"), "The answer comes back.")
        self.assertEqual([row.waits for row in table], [True, True, True, False, True])
        self.assertEqual([row.slowest for row in table], [False, True, False, False, False])

    def test_the_answers_are_the_ones_of_the_simulation(self):
        shop = build(example("shop"))
        table = rows(shop, main_run(shop))
        self.assertEqual([row.without for row in table][:4], [STOPS, STOPS, UNKNOWN, CHANGED])

    def test_an_unknown_time_is_said(self):
        steps = [{"on": "a", "say": "x", "takes": "2 s"}, {"on": "a", "say": "y"}]
        data = build({"parts": {"a": "A"}, "runs": {"r": {"steps": steps}}})
        said = ["2 s", "time not known, at least 2 s so far"]
        self.assertEqual([r.so_far for r in rows(data, main_run(data))], said)
        self.assertEqual(say_time(86_400_000 * 2), "2 days")


class Picture(unittest.TestCase):
    def test_every_run_can_be_drawn(self):
        for data in (example("shop"), example("new-teammate"), drawing("bank")):
            for id_ in data["runs"]:
                full, run, svg = picture(data, id_)
                xml.fromstring(svg)
                self.assertEqual(svg.count('<g class="row"'), len(run.steps))
                parts = set(re.findall(r'data-part="([\w-]+)"', svg))
                self.assertLessEqual(parts, set(full.parts))

    def test_nothing_is_outside_the_picture(self):
        for data in (example("shop"), drawing("bank"), drawing("platform")):
            _, _, svg = picture(data)
            x, y, w, h = map(float, re.search(r'viewBox="([^"]+)"', svg)[1].split())
            for box in re.finditer(
                r'<rect[^>]*? x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)"', svg
            ):
                left, top, wide = map(float, box.groups())
                self.assertTrue(x <= left and left + wide <= x + w and y <= top < y + h, box[0])

    def test_a_step_inside_one_part(self):
        steps = [{"on": "a", "say": "It thinks."}]
        _, _, svg = picture({"parts": {"a": "A"}, "runs": {"r": {"steps": steps}}})
        self.assertNotIn('class="line"', svg)
        self.assertIn("It thinks.", svg)


if __name__ == "__main__":
    unittest.main()
