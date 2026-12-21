# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import copy
import unittest
import xml.etree.ElementTree as xml

from engine.change import change
from engine.check import problems
from engine.compare import CHANGED, GONE, NEW, compare, say, stops, unsaid
from engine.compose import compose
from engine.look import full_look
from engine.model import build
from engine.place import SIZES, Box
from engine.redline import _covers, _frame, redline, together
from engine.text import width
from tests.support import LOOK, drawing, example

SHOP = example("shop")


def changed(patch, data=SHOP):
    return compare(build(data), build(change(data, patch)[0]))


def kinds(table):
    return {id_: one.kind for id_, one in table.items()}


class Compare(unittest.TestCase):
    def test_nothing(self):
        for data in (SHOP, drawing("bank")):
            found = compare(build(data), build(copy.deepcopy(data)))
            self.assertTrue(found.same)
            self.assertEqual(say(found), ["Nothing changed."])

    def test_new_gone_and_changed(self):
        found = changed(
            {
                "parts": {
                    "cache": {"name": "Cache", "is": "store"},
                    "mail": None,
                    "db": {"name": "Shop data", "facts": {"Owner": ["Data team", "chat"]}},
                },
                "links": {"api > cache": "reads", "api > db": {"waits": False}},
                "groups": {"own": "Our cloud"},
            }
        )
        self.assertEqual(kinds(found.parts), {"cache": NEW, "mail": GONE, "db": CHANGED})
        self.assertEqual(
            kinds(found.links), {"api > cache": NEW, "queue > mail": GONE, "api > db": CHANGED}
        )
        said = "\n".join(say(found))
        self.assertIn('Shop data: name was "Orders", now "Shop data"; Owner was', said)
        self.assertIn("no longer waits for an answer", said)
        self.assertIn('Group "Our network" is now "Our cloud".', said)

    def test_a_new_id_is_not_a_new_part(self):
        data = {
            "parts": {"a": "App", "b": {"name": "Data", "is": "store"}},
            "links": {"a > b": "reads", "a > b #2": "writes"},
            "runs": {"r": {"steps": [{"on": "a < b", "say": "x", "without": {"b": "stop"}}]}},
        }
        new = {
            "parts": {"a": "App", "store": {"name": "Data", "is": "store"}},
            "links": {"a > store": "reads", "a > store #2": "writes"},
            "runs": {
                "r": {"steps": [{"on": "a < store", "say": "x", "without": {"store": "stop"}}]}
            },
        }
        self.assertTrue(compare(build(data), build(new)).same)

    def test_a_new_id_in_a_process_and_a_plan(self):
        def drawn(id_):
            return build(
                {
                    "parts": {id_: "Clerk", "b": "B"},
                    "links": {f"{id_} > b": "asks"},
                    "runs": {"day": {"steps": [{"on": f"{id_} > b", "say": "The clerk asks."}]}},
                    "processes": {"p": {"runs": ["day"], "asks": {f"{id_} #2": "Fine?"}}},
                    "plans": {"m": {"rows": {"x": {"by": id_, "on": "2027-01-04"}}}},
                }
            )

        self.assertTrue(compare(drawn("old"), drawn("new")).same)

    def test_two_parts_with_one_name_stay_apart(self):
        old = {"parts": {"a": "App", "x1": "Worker", "x2": "Worker"}}
        new = {"parts": {"a": "App", "y1": "Worker"}}
        found = compare(build(old), build(new))
        self.assertEqual(kinds(found.parts), {"x1": GONE, "x2": GONE, "y1": NEW})

    def test_runs(self):
        data = copy.deepcopy(SHOP)
        steps = data["runs"]["order"]["steps"]
        steps[1]["takes"] = "3 s"
        self.assertIn("now 3 s", "".join(say(compare(build(SHOP), build(data)))))
        del steps[-1]
        self.assertIn("had 5 steps, now 4", "".join(say(compare(build(SHOP), build(data)))))


class Stops(unittest.TestCase):
    def test_a_part_that_stops_more_now(self):
        data = copy.deepcopy(SHOP)
        steps = data["runs"]["order"]["steps"]
        queue = next(step for step in steps if step["on"] == "api > queue")
        queue["without"]["queue"] = "stop: the customer sees an error"
        self.assertEqual(
            stops(compare(build(SHOP), build(data))),
            [
                "Without Mail queue, a customer orders: it stops at step 4. "
                "Before: it goes on, but changes."
            ],
        )
        self.assertEqual(stops(compare(build(SHOP), build(copy.deepcopy(SHOP)))), [])

    def test_a_new_part_that_stops_the_run(self):
        data = change(SHOP, {"parts": {"tax": "Tax service"}, "links": {"api > tax": "asks"}})[0]
        tax = {"on": "api > tax", "say": "It asks.", "without": {"tax": "stop"}}
        data["runs"]["order"]["steps"].insert(1, tax)
        said = stops(compare(build(SHOP), build(data)))
        self.assertIn(
            "Without Tax service, which is new, a customer orders: it stops at step 2.", said
        )

    def test_a_changed_run_says_what_nobody_knows(self):
        data = change(SHOP, {"parts": {"tax": "Tax service"}, "links": {"api > tax": "asks"}})[0]
        data["runs"]["order"]["steps"].insert(1, {"on": "api > tax", "say": "It asks."})
        self.assertIn("Tax service", unsaid(compare(build(SHOP), build(data)))[0])
        self.assertEqual(unsaid(compare(build(SHOP), build(copy.deepcopy(SHOP)))), [])


class Numbers(unittest.TestCase):
    def test_a_step_has_the_number_of_the_picture(self):
        """After two ways of two steps, the fourth number is the sixth entry."""
        ways = [
            [{"on": f"a > {one}", "say": "x"}, {"on": f"a < {one}", "say": "x"}] for one in "bc"
        ]
        last = {"on": "a > d", "say": "x"}
        data = {
            "parts": {id_: id_.upper() for id_ in "abcd"},
            "links": {f"a > {id_}": "x" for id_ in "bcd"},
            "runs": {"r": {"name": "Go", "steps": [{"on": "a", "say": "x"}, {"together": ways}]}},
        }
        steps = data["runs"]["r"]["steps"]
        old = copy.deepcopy(data)
        old["runs"]["r"]["steps"] = [*steps, {**last, "without": {"d": "go on: later"}}]
        data["runs"]["r"]["steps"] = [*steps, {**last, "without": {"d": "stop: gone"}}]
        said = stops(compare(build(old), build(data)))
        self.assertEqual(
            said, ["Without D, go: it stops at step 4. Before: it goes on, but changes."]
        )


class Redline(unittest.TestCase):
    PATCH = {
        "parts": {
            "fraud": {"name": "Fraud check", "in": "core"},
            "redis": None,
            "pg": {"name": "Shop DB"},
        },
        "links": {"pay > fraud": "score", "cart > pg": "SQL"},
    }

    def test_both_versions_are_on_one_sheet(self):
        found = changed(self.PATCH, drawing("platform"))
        for tall in (False, True):
            both, sheet = together(found, tall)
            self.assertEqual(problems(both, sheet), [])
            self.assertEqual(set(sheet.boxes), set(found.before.parts) | set(found.after.parts))
            svg = redline(found, both, sheet, full_look(LOOK))
            xml.fromstring(svg)
            for kind in (NEW, GONE, CHANGED):
                self.assertEqual(svg.count(f'<rect class="{kind}"'), 1, kind)
            self.assertIn(">was Orders DB<", svg)
            self.assertIn("3 new, 2 gone, 1 changed", svg)

    def test_a_tag_stays_beside_the_arrows(self):
        look, box = full_look(LOOK), Box(100, 100, 200, 72)
        for lines in (
            [[(270, 0), (270, 100)]],
            [[(270, 0), (270, 100)], [(270, 172), (270, 300)]],
            [[(20, 100), (400, 100)]],
        ):
            tag = _frame(box, CHANGED, "changed", look, look["day"], lines, ring=False)
            x, y, wide = (
                float(tag.split(f'{name}="')[1].split('"')[0]) for name in ("x", "y", "width")
            )
            self.assertEqual(_covers(Box(x, y, wide, 19), lines), 0, lines)

    def test_a_part_that_is_gone_keeps_its_icon(self):
        look = {**LOOK, "icons": {"truck": "M3 7h11v9H3z"}}
        parts = {"van": {"name": "Van", "icon": "truck"}, "shop": "Shop"}
        found = compare(build({"parts": parts, "look": look}), build({"parts": {"shop": "Shop"}}))
        both, sheet = together(found)
        svg = redline(found, both, sheet, full_look(both.look))
        self.assertIn("M3 7h11v9H3z", svg)

    def test_old_places_stay(self):
        data = drawing("platform")
        data["sizes"] = SIZES
        data["places"] = {id_: [b.x, b.y] for id_, b in compose(build(data)).boxes.items()}
        _, sheet = together(changed(self.PATCH, data))
        for id_, (x, y) in data["places"].items():
            self.assertEqual((sheet.boxes[id_].x, sheet.boxes[id_].y), (x, y), id_)


if __name__ == "__main__":
    unittest.main()

    def test_the_signs_fit_in_a_narrow_picture(self):
        old = {"parts": {"a": "A", "b": "B", "c": "C"}, "links": {"a > b": "x", "b > c": "y"}}
        new = {"parts": {"a": "New A", "b": "B", "d": "D"}, "links": {"a > b": "x", "b > d": "y"}}
        found = compare(build(old), build(new))
        drawing_, sheet = together(found)
        svg = xml.fromstring(redline(found, drawing_, sheet, full_look(LOOK)))
        x, _, wide, _ = map(float, svg.get("viewBox").split())
        [last] = [one for one in svg.iter() if one.text == "Thin: the same as before"]
        self.assertLess(float(last.get("x")) + width(last.text, 13), x + wide)
