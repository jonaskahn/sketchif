# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path

from engine.change import change, piece
from engine.compare import compare, say, stops
from engine.compose import compose
from engine.look import full_look
from engine.model import DrawingError, build
from engine.nest import bring_inner, nest_notes, places, standing_alone, walk_nested, where, why
from engine.place import Box
from engine.redline import together
from engine.runs import CHANGED, STOPS, UNKNOWN, WORKS
from formats.data import to_text
from formats.drawio import to_drawio
from formats.mermaid import to_markdown
from formats.scene import scenes

from .support import LOOK, ROOT

SCRIPT = ROOT / "skills" / "sketchif" / "scripts" / "sketchif.py"


def kubernetes(change=lambda data: None):
    """Two levels inside: the scheduler, and its filters. The kubelet is used twice."""
    data = json.loads((ROOT / "examples" / "kubernetes.json").read_text(encoding="utf-8"))
    data["look"] = {**LOOK, "icons": data["look"]["icons"]}
    change(data)
    return data


def nested(levels, boxes="a"):
    """A chain of drawings: in each one, these boxes hold the next."""

    def one(level):
        holds = {"inside": f"l{level + 1}"} if level < levels else {}
        ways = ["in > a", *(["a"] if holds else []), "a > b"]
        steps = [{"on": on, "say": "Go.", "without": {"a": "stop: no work"}} for on in ways]
        return {
            "parts": {"in": "In", "b": "End", **{id_: {"name": id_, **holds} for id_ in boxes}},
            "links": {"in > a": "x", "a > b": "y"},
            "runs": {"r": {"steps": steps}},
        }

    return {**one(0), "inner": {f"l{level}": one(level) for level in range(1, levels + 1)}}


class Reading(unittest.TestCase):
    def refused(self, change):
        with self.assertRaises(DrawingError) as caught:
            build(kubernetes(change))
        return "\n".join(caught.exception.problems)

    def test_places_are_paths(self):
        found = places(build(kubernetes()))
        self.assertEqual(list(found), ["", "sched", "sched/filter", "k1", "k2"])
        self.assertIs(found["k1"].drawing, found["k2"].drawing)

    def test_a_step_takes_as_long_as_the_steps_inside(self):
        step = build(kubernetes()).runs["deploy"].steps[5]
        self.assertEqual(step.takes, 1 + 6 + 1 + 6 + 1 + 1 + 15)

    def test_a_drawing_can_go_as_deep_as_people_want(self):
        found = places(build(nested(40)))
        self.assertEqual(max(path.count("/") + 1 for path in found if path), 40)

    def test_a_stop_at_the_bottom_reaches_the_top(self):
        drawing = build(nested(40))
        end = walk_nested(places(drawing), "", drawing.runs["r"], {"/".join("a" * 41)})
        self.assertEqual((end.result, end.end), ("stops", 1))

    def test_one_drawing_in_two_boxes_of_each_level_soon_opens_too_often(self):
        """Twice as many places with each level: 40 levels of it must not run for ever."""
        self.assertEqual(len(places(build(nested(8, boxes="ab")))), 2**9 - 1)
        with self.assertRaises(DrawingError) as caught:
            build(nested(40, boxes="ab"))
        self.assertIn("1000 is the most for one page", str(caught.exception))

    def test_no_loops(self):
        def loop(data):
            data["inner"]["filter"]["parts"]["fit"]["inside"] = "scheduler"

        self.assertIn("inside itself: scheduler > filter > scheduler", self.refused(loop))

    def test_names_that_are_not_there(self):
        def holds(data):
            data["parts"]["etcd"]["inside"] = "raft"

        def run(data):
            data["runs"]["deploy"]["steps"][5]["run"] = "nap"

        def door(data):
            data["links"]["api > sched"]["enters"] = "gate"

        def unused(data):
            data["inner"]["raft"] = copy.deepcopy(data["inner"]["kubelet"])

        self.assertIn('Part "etcd" holds "raft"', self.refused(holds))
        self.assertIn('step 6: "scheduler" has no run "nap"', self.refused(run))
        self.assertIn('enters "gate", but "sched" has no such part inside', self.refused(door))
        self.assertIn('No part holds the drawing "raft"', self.refused(unused))

    def test_a_smaller_drawing_has_no_look_of_its_own(self):
        def own(data):
            data["inner"]["filter"]["look"] = {}

        self.assertIn('"filter" has its own "look"', self.refused(own))

    def test_problems_inside_say_where_they_are(self):
        def broken(data):
            data["inner"]["filter"]["runs"]["check"]["steps"][0]["on"] = "nodes > moon"

        self.assertIn('In "filter": Run "check", step 1', self.refused(broken))

    def test_a_run_that_never_goes_inside(self):
        def passes(data):
            del data["runs"]["deploy"]["steps"][5]

        self.assertIn("it passes Scheduler, but no step", nest_notes(build(kubernetes(passes)))[0])
        self.assertEqual(nest_notes(build(kubernetes())), [])


class Stops(unittest.TestCase):
    def ask(self, *off):
        drawing = build(kubernetes())
        return walk_nested(places(drawing), "", drawing.runs["deploy"], set(off))

    def test_a_stop_two_levels_down_stops_the_big_run(self):
        end = self.ask("sched/filter/good")
        self.assertEqual((end.result, end.end), (STOPS, 5))
        self.assertEqual(where(end), ", in Scheduler at step 2, in Filter at step 5")
        self.assertEqual(why(end), ["no node fits, so the Pod waits"])

    def test_it_never_guesses(self):
        end = self.ask("sched/reserve")
        self.assertEqual((end.result, end.missing), (UNKNOWN, "reserve"))

    def test_another_way_inside_is_another_way_outside(self):
        end = self.ask("sched/score")
        self.assertEqual((end.result, end.skipped), (CHANGED, {}))
        self.assertEqual(self.ask().result, WORKS)

    def test_one_of_two_can_break(self):
        self.assertEqual(len(self.ask("k1/reg").skipped), 3)
        self.assertEqual(len(self.ask("k1/reg", "k2/reg").skipped), 6)


class Exports(unittest.TestCase):
    def test_draw_io_has_a_page_for_each_drawing(self):
        big = build(kubernetes())
        inside = {id_: (one, compose(one)) for id_, one in big.inner.items()}
        file = xml.fromstring(to_drawio(big, compose(big), full_look(LOOK), inside=inside))
        pages = [page.get("id") for page in file]
        self.assertEqual(pages, ["drawing", "in-scheduler", "in-filter", "in-kubelet"])
        links = {one.get("link") for one in file.iter("object")} - {None}
        self.assertEqual(links, {f"data:page/id,{id_}" for id_ in pages[1:]})

    def test_mermaid_has_a_block_for_each_drawing(self):
        big = build(kubernetes())
        text = to_markdown([big, *big.inner.values()])
        self.assertEqual(text.count("```mermaid\n"), 4)
        self.assertEqual(text.count("flowchart LR\n"), 4)
        first, *rest = text.split("```mermaid\n")[1:]
        self.assertIn('api -.->|"5: new Pods"| sched', first)
        self.assertNotIn("Scheduling queue", first)
        self.assertIn("Scheduling queue", rest[0])
        self.assertEqual(text.count("Network plugin"), 1)  # two boxes hold it, and it's drawn once

    def test_the_ways_in_and_out_have_tags(self):
        """The same ones as at the edge of a smaller drawing on the page."""
        big = build(kubernetes())
        all_ = scenes(big, compose(big), [compose(one) for one in big.inner.values()])
        tags = {
            id_: [(t["part"], t["words"], t["up"]) for t in its["doors"]]
            for id_, (_, its) in all_.items()
        }
        self.assertEqual(tags[None], [])
        self.assertEqual(
            tags["scheduler"], [("queue", "from API server", None), ("bind", "to API server", None)]
        )
        self.assertEqual(
            tags["filter"],
            [("nodes", "from Scheduling queue", "scheduler"), ("good", "to Score", "scheduler")],
        )
        self.assertEqual(len(tags["kubelet"]), 2)  # two boxes hold it, and their tags are the same
        for id_, (one, its) in all_.items():
            for tag in its["doors"]:
                spot = Box(*tag["at"])
                boxes = [Box(*part["at"]) for part in its["parts"].values()]
                self.assertFalse(any(spot.hits(box) for box in boxes), f"{id_} {tag['words']}")
                self.assertIn(tag["part"], one.parts)

    def test_one_of_them_alone(self):
        one = standing_alone(build(kubernetes()), "sched")
        self.assertEqual(list(one.inner), ["filter"])
        self.assertEqual(list(places(build(one.source))), ["", "filter"])
        with self.assertRaises(DrawingError) as error:
            standing_alone(build(kubernetes()), "etcd")
        self.assertIn("The places are: sched, sched/filter, k1, k2", str(error.exception))


class Changes(unittest.TestCase):
    def change(self, patch, data=None):
        after, said = change(data or kubernetes(), patch)
        build(after)  # it is still a drawing
        return after, said

    def test_a_box_that_holds_nothing_any_more_has_no_doors(self):
        after, said = self.change({"parts": {"sched": {"inside": None}}})
        self.assertEqual(list(after["inner"]), ["kubelet"])
        self.assertIn("inner: removed scheduler", said)
        for key in ("api > sched", "sched > api"):
            self.assertFalse({"enters", "leaves"} & set(after["links"][key]), key)
        self.change({"inner": {"scheduler": {"parts": {"filter": {"inside": None}}}}})

    def test_a_part_inside_goes_with_its_door_and_its_steps(self):
        after, said = self.change({"inner": {"scheduler": {"parts": {"queue": None}}}})
        self.assertIn("inner scheduler: parts: removed queue", said)
        self.assertNotIn("enters", after["links"]["api > sched"])
        self.assertEqual(len(after["inner"]["scheduler"]["runs"]["place"]["steps"]), 6)

    def test_a_drawing_goes_with_the_last_box_that_holds_it(self):
        data = kubernetes(lambda d: d.update(inside={"sched/filter": "go", "k1": "pass"}))
        after, said = self.change({"parts": {"sched": None}}, data)
        self.assertEqual(list(after["inner"]), ["kubelet"])
        self.assertEqual(after["inside"], {"k1": "pass"})
        self.assertIn("inner: removed filter", said)
        after, _ = self.change({"parts": {"k1": None}}, after)
        self.assertEqual(list(after["inner"]), ["kubelet"])
        after, _ = self.change({"parts": {"k2": None}}, after)
        self.assertNotIn("inner", after)

    def test_a_piece_by_its_path(self):
        data = kubernetes()
        self.assertEqual(list(piece(data, "sched/filter/good")["parts"]), ["good"])
        self.assertIn("filter", piece(data, "sched/filter")["inner"])
        for wrong in ("sched/good", "api/x", "sched/filter/x"):
            with self.assertRaises(KeyError):
                piece(data, wrong)

    def test_compare_looks_inside(self):
        after, _ = self.change({"inner": {"filter": {"parts": {"fit": {"name": "Room"}}}}})
        found = compare(build(kubernetes()), build(after))
        self.assertEqual(say(found), ["Changed: Scheduler: changed inside."])
        titles = [title for title, _ in found.inner]
        self.assertEqual(titles, ["Inside the scheduler", "Inside Filter"])
        self.assertIn('name was "Enough room", now "Room"', say(found.inner[1][1])[0])
        self.assertTrue(compare(build(kubernetes()), build(kubernetes())).same)
        together(found)

    def test_compare_knows_what_stops_inside(self):
        before, after = kubernetes(), kubernetes()
        for step in after["inner"]["filter"]["runs"]["check"]["steps"]:
            if "fit" in step.get("without", {}):
                step["without"]["fit"] = "stop: nobody knows"
        found = compare(build(before), build(after))
        self.assertTrue(found.same)
        self.assertEqual(say(found), [])
        self.assertEqual(
            stops(found),
            [
                "Without Enough room in Filter, start two copies of an app: it stops at step 6, in "
                "Scheduler at step 2, in Filter at step 4. Before: it goes on, but changes."
            ],
        )
        self.assertEqual(
            [title for title, _ in found.inner], ["Inside the scheduler", "Inside Filter"]
        )

    def test_the_file_has_a_line_for_each_part_at_every_level(self):
        text = to_text(kubernetes())
        self.assertEqual(json.loads(text), kubernetes())
        self.assertIn('\n        "open": {', text)


class Choice(unittest.TestCase):
    def test_one_word_or_an_answer_for_each_place(self):
        for good in ("ask", "pass", {}, {"sched/filter": "pass"}, {"*": "always", "sched": "pass"}):
            self.assertEqual(build(kubernetes(lambda d, g=good: d.update(inside=g))).inside, good)
        for bad in ("in", None, 3, {"etcd": "go"}, {"sched": "in"}, {"": "go"}, {"*": "go"}):
            with self.assertRaises(DrawingError, msg=bad) as error:
                build(kubernetes(lambda d, b=bad: d.update(inside=b)))
            self.assertIn('"inside"', str(error.exception))


class Files(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.folder = Path(self.box.name)

    def run_script(self, *words):
        return subprocess.run(
            [sys.executable, SCRIPT, *words],
            capture_output=True,
            text=True,
            cwd=self.folder,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def test_a_smaller_drawing_in_its_own_file(self):
        data = kubernetes()
        own = {"format": 1, "look": {"name": "Its own"}, **data["inner"]["filter"]}
        (self.folder / "filter.json").write_text(json.dumps(own), encoding="utf-8")
        inside = data["inner"]["filter"]
        data["inner"]["filter"] = "filter.json"
        self.assertEqual(bring_inner(data, [self.folder]), ["Copied filter.json into the drawing."])
        self.assertEqual(data["inner"]["filter"], inside)
        for name in ("moon.json", "../outside.json"):
            with self.assertRaises(DrawingError):
                bring_inner({"inner": {"filter": name}}, [self.folder])

    def test_every_drawing_keeps_its_places(self):
        (self.folder / "k.json").write_text(json.dumps(kubernetes()), encoding="utf-8")
        made = self.run_script("make", "k.json")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        shown = self.run_script("export", "k.html", "json", "-o", "back.json")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        back = json.loads((self.folder / "back.json").read_text(encoding="utf-8"))
        self.assertEqual(
            set(back["inner"]["filter"]["places"]), set(back["inner"]["filter"]["parts"])
        )
        self.assertNotIn("takes", back["runs"]["deploy"]["steps"][5])

    def test_every_drawing_is_a_picture_of_its_own(self):
        (self.folder / "k.json").write_text(json.dumps(kubernetes()), encoding="utf-8")
        said = self.run_script("export", "k.json", "svg", "--all").stdout.splitlines()
        names = ["k.svg", "k-scheduler.svg", "k-filter.svg", "k-kubelet.svg"]
        self.assertEqual(said[-4:], [f"Saved {name}" for name in names])
        for name in names:
            self.assertIn("<svg", (self.folder / name).read_text(encoding="utf-8")[:200])

    def test_the_page_holds_every_level_once(self):
        (self.folder / "k.json").write_text(json.dumps(kubernetes()), encoding="utf-8")
        self.run_script("make", "k.json")
        page = (self.folder / "k.html").read_text(encoding="utf-8")
        self.assertEqual(
            re.findall(r'<div data-drawing="(\w+)">', page), ["scheduler", "filter", "kubelet"]
        )
        ids = re.findall(r'<\w+[^>]*? id="([^"]+)"', page)
        self.assertEqual(sorted(ids), sorted(set(ids)))


if __name__ == "__main__":
    unittest.main()
