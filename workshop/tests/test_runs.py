# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import unittest

from engine import runs
from engine.model import build


def shop():
    return build(
        {
            "parts": {"app": "App", "api": "API", "db": "Data", "mail": "Email"},
            "links": {"app > api": "", "api > db": "", "api > mail": ""},
            "runs": {
                "order": {
                    "steps": [
                        {"on": "app > api", "say": "sends"},
                        {
                            "on": "api > db",
                            "say": "saves",
                            "without": {"db": "stop: the customer sees an error"},
                        },
                        {
                            "on": "api > mail",
                            "say": "mails",
                            "without": {"mail": "go on: the email waits"},
                        },
                        {"on": "app < api", "say": "answers"},
                    ]
                }
            },
        }
    )


class Walk(unittest.TestCase):
    def outcome(self, *off):
        drawing = shop()
        return runs.walk(drawing.runs["order"], drawing, off)

    def test_everything_on(self):
        self.assertEqual(self.outcome().result, runs.WORKS)

    def test_a_stop_ends_the_run_there(self):
        outcome = self.outcome("db")
        self.assertEqual(
            (outcome.result, outcome.end, outcome.say),
            (runs.STOPS, 1, "the customer sees an error"),
        )

    def test_go_on_skips_one_step(self):
        outcome = self.outcome("mail")
        self.assertEqual((outcome.result, outcome.skipped), (runs.CHANGED, {2: "the email waits"}))

    def test_no_answer_is_never_a_guess(self):
        outcome = self.outcome("api")
        self.assertEqual((outcome.result, outcome.end, outcome.missing), (runs.UNKNOWN, 0, "api"))

    def test_nothing_begins_without_the_first_part(self):
        outcome = self.outcome("app")
        self.assertEqual((outcome.result, outcome.say), (runs.STOPS, runs.NEVER))
        self.assertNotIn("app", runs.fates(shop()))

    def test_a_part_that_is_left_out_does_nothing_later(self):
        steps = [
            {"on": "api > queue", "say": "queues", "without": {"queue": "go on: the email waits"}},
            {"on": "queue > mail", "say": "sends"},
        ]
        data = {
            "parts": {"api": "API", "queue": "Queue", "mail": "Email"},
            "links": {"api > queue": "", "queue > mail": ""},
            "runs": {"r": {"steps": steps}},
        }
        run = build(data).runs["r"]
        outcome = runs.walk(run, build(data), {"queue"})
        self.assertEqual(outcome.result, runs.CHANGED)
        self.assertEqual(outcome.skipped, {0: "the email waits", 1: ""})
        self.assertEqual(runs.walk(run, build(data), {"mail"}).result, runs.UNKNOWN)

    def test_two_parts_off(self):
        self.assertEqual(self.outcome("mail", "db").result, runs.STOPS)

    def test_open_questions(self):
        self.assertEqual(
            [(n, part.id) for _, n, part in runs.open_questions(shop())], [("1", "api")]
        )


if __name__ == "__main__":
    unittest.main()
