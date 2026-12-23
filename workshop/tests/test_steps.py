# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import re
import unittest
import xml.etree.ElementTree as xml

from engine.check import notes
from engine.compose import compose
from engine.lanes import lane_of, paint_lanes
from engine.look import full_look
from engine.model import build
from engine.runs import CHANGED, STOPS, UNKNOWN, main_run, say_time
from engine.steps import paint_steps, rows
from tests.support import LOOK, drawing, example


def words_of(svg):
    return " ".join(re.findall(r">([^<]+)</text>", svg))


def picture(data, run=None):
    full = build(data)
    run = full.runs[run] if run else main_run(full)
    return full, run, paint_steps(full, run, full_look(full.look, full.groups))


class Rows(unittest.TestCase):
    def test_nobody_is_the_slowest_while_a_time_is_missing(self):
        shop = example("shop")
        steps = next(iter(shop["runs"].values()))["steps"]
        del steps[0]["takes"]
        shop = build(shop)
        self.assertFalse(any(row.slowest for row in rows(shop, main_run(shop))))

    def test_a_row_for_each_step(self):
        shop = build(example("shop"))
        table = rows(shop, main_run(shop))
        self.assertEqual([row.number for row in table], ["1", "2", "3", "4", "5"])
        self.assertEqual((table[0].start, table[0].end), ("app", "api"))
        self.assertEqual((table[4].start, table[4].end), ("api", "app"), "The answer comes back.")
        self.assertEqual([row.waits for row in table], [True, True, True, False, True])
        self.assertEqual([row.slowest for row in table], [False, True, False, False, False])

    def test_the_answers_are_the_ones_of_the_simulation(self):
        shop = build(example("shop"))
        table = rows(shop, main_run(shop))
        self.assertEqual([row.without for row in table][:4], [STOPS, STOPS, UNKNOWN, CHANGED])

    def test_nobody_asks_for_the_part_that_begins(self):
        shop = build(example("shop"))
        self.assertEqual(rows(shop, main_run(shop))[4].why, "", "The app began it.")

    def test_an_unknown_time_is_said(self):
        steps = [{"on": "a", "say": "x", "takes": "2 s"}, {"on": "a", "say": "y"}]
        data = build({"parts": {"a": "A"}, "runs": {"r": {"steps": steps}}})
        said = ["2 s", "time not known, at least 2 s so far"]
        self.assertEqual([r.so_far for r in rows(data, main_run(data))], said)
        self.assertEqual(say_time(86_400_000 * 2), "2 days")
        self.assertEqual(say_time(86_400_000 * 365), "1 year")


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
        _, _, svg = picture({"look": LOOK, "parts": {"a": "A"}, "runs": {"r": {"steps": steps}}})
        self.assertNotIn('class="line"', svg)
        self.assertIn("It thinks.", svg)


class Origin(unittest.TestCase):
    def test_the_picture_says_where_the_times_come_from(self):
        for origin, words in (
            ("made up", "The times are made up."),
            ("logs of May", "The times come from: logs of May."),
        ):
            data = {**example("shop"), "times": origin}
            drawing, look = build(data), full_look(LOOK)
            run = drawing.runs["order"]
            for draw in (paint_steps, paint_lanes):
                self.assertIn(words, words_of(draw(drawing, run, look)))

    def test_no_origin_is_said_and_never_guessed(self):
        data = example("shop")
        del data["times"]
        drawing = build(data)
        svg = paint_steps(drawing, drawing.runs["order"], full_look(LOOK))
        self.assertNotIn("The times", words_of(svg))
        said = notes(drawing, compose(drawing))
        self.assertTrue(any(line.startswith("No source") and "the times" in line for line in said))


class Lanes(unittest.TestCase):
    def lanes(self, data):
        full = build(data)
        what, lane = lane_of(full, main_run(full))
        return what, list(dict.fromkeys(lane.values()))

    def test_people_who_share_an_owner_share_a_lane(self):
        what, names = self.lanes(drawing("platform"))
        self.assertEqual((what, names), ("Owner", ["Shop team", "Platform team", "Money team"]))

    def test_a_part_without_the_fact_stands_alone(self):
        data = drawing("platform")
        del data["parts"]["web"]["facts"]
        what, names = self.lanes(data)
        self.assertEqual((what, names[0], len(names)), ("Owner", "Web shop", 4))

    def test_a_fact_that_is_different_everywhere_makes_no_lanes(self):
        what, names = self.lanes(drawing("bank"))
        self.assertEqual(
            (what, names), ("group", ["Bank app", "Way in", "Spring Boot services on AKS"])
        )

    def test_a_lane_for_each_part_when_nothing_brings_them_together(self):
        what, names = self.lanes(example("new-teammate"))
        self.assertEqual((what, names[0]), ("part", "Team lead"))

    def test_every_run_can_be_drawn(self):
        for data in (example("shop"), example("new-teammate"), drawing("bank")):
            full = build(data)
            for run in full.runs.values():
                svg = paint_lanes(full, run, full_look(full.look, full.groups))
                xml.fromstring(svg)
                self.assertEqual(svg.count('<g class="row"'), len(run.steps))


if __name__ == "__main__":
    unittest.main()
