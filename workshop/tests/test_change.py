# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import copy
import unittest

from engine.change import change, piece
from engine.model import build
from tests.support import example

SHOP = example("shop")


class Changes(unittest.TestCase):
    def test_one_fact(self):
        after, said = change(
            SHOP, {"parts": {"queue": {"facts": {"Owner": ["Mail team", "chat"]}}}}
        )
        self.assertEqual(said, ["parts: changed queue"])
        self.assertEqual(after["parts"]["queue"]["facts"]["Owner"], ["Mail team", "chat"])
        self.assertEqual(after["parts"]["queue"]["name"], "Mail queue")

    def test_the_old_data_stays_as_it_was(self):
        copy_ = copy.deepcopy(SHOP)
        change(SHOP, {"parts": {"mail": None}})
        self.assertEqual(SHOP, copy_)

    def test_removing_a_part_removes_what_hangs_on_it(self):
        after, said = change(SHOP, {"parts": {"queue": None}})
        build(after)
        self.assertNotIn("api > queue", after["links"])
        self.assertNotIn("queue > mail", after["links"])
        self.assertEqual(len(after["runs"]["order"]["steps"]), 4)
        self.assertIn("parts: removed queue", said)
        self.assertIn('run "order": steps removed with their part or link: 1', said)

    def test_a_short_link_can_get_a_fact(self):
        after, _ = change(SHOP, {"links": {"queue > mail": {"facts": {"Port": "5432"}}}})
        self.assertEqual(
            after["links"]["queue > mail"], {"name": "reads", "facts": {"Port": "5432"}}
        )

    def test_add_a_part_and_a_link(self):
        after, said = change(SHOP, {"parts": {"cache": "Cache"}, "links": {"api > cache": "reads"}})
        self.assertEqual(said, ["parts: added cache", "links: added api > cache"])
        build(after)

    def test_a_new_part_keeps_its_unknown_facts(self):
        after, _ = change(SHOP, {"parts": {"cache": {"name": "Cache", "facts": {"Owner": None}}}})
        self.assertEqual(after["parts"]["cache"]["facts"], {"Owner": None})

    def test_lost_steps_are_said(self):
        steps = SHOP["runs"]["order"]["steps"][:1]
        _, said = change(SHOP, {"runs": {"order": {"steps": steps}}})
        self.assertTrue(any("now it has 1" in line for line in said), said)

    def test_an_empty_list_means_not_known(self):
        after, _ = change(SHOP, {"parts": {"api": {"facts": {"Owner": []}}}})
        self.assertIsNone(build(after).parts["api"].facts[0].value)


class Named(unittest.TestCase):
    """What a process and a plan name goes with the part, the group or the run."""

    def test_they_let_go_of_what_is_gone(self):
        steps = [{"on": "a", "say": "It works."}, {"on": "b", "say": "It checks."}]
        data = {
            "groups": {"g": "Team"},
            "parts": {"a": {"name": "A", "in": "g"}, "b": "B"},
            "links": {"a > b": "asks"},
            "runs": {"yes": {"steps": steps}, "no": {"steps": steps[:1]}},
            "processes": {
                "p": {
                    "runs": ["yes", "no"],
                    "asks": {
                        "a": {"say": "Fine?", "ways": {"yes": "y", "no": "n"}},
                        "b": "And now?",
                    },
                },
                "q": {"runs": ["no"]},
            },
            "plans": {
                "m": {
                    "rows": {"x": {"by": "g", "part": "b", "from": "2027-01-04", "takes": "1 week"}}
                }
            },
        }
        patch = {"parts": {"b": None}, "runs": {"no": None}, "groups": {"g": None}}
        after, _ = change(data, {**patch, "parts": {"b": None, "a": {"in": None}}})
        self.assertEqual(
            after["processes"],
            {"p": {"runs": ["yes"], "asks": {"a": {"say": "Fine?", "ways": {"yes": "y"}}}}},
        )
        self.assertEqual(
            after["plans"]["m"]["rows"]["x"], {"from": "2027-01-04", "takes": "1 week"}
        )
        build(after)


class Pieces(unittest.TestCase):
    def test_a_part_comes_with_its_links(self):
        self.assertEqual(set(piece(SHOP, "queue")["links"]), {"api > queue", "queue > mail"})

    def test_unknown_id(self):
        with self.assertRaises(KeyError):
            piece(SHOP, "nothing")


if __name__ == "__main__":
    unittest.main()
