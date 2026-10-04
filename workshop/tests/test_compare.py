# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import copy
import unittest

from engine.change import change
from engine.compare import CHANGED, GONE, NEW, compare, say
from engine.model import build
from tests.support import drawing, example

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


if __name__ == "__main__":
    unittest.main()
