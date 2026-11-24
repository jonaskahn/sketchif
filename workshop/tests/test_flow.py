# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Several runs as one process: what is merged, where it stands, and what the check finds."""

import os
import random
import unittest
from copy import deepcopy

from engine.check import notes
from engine.compose import compose
from engine.flow import ALL, ASK, END, START, STEP, flow_of
from engine.flow_place import sheet_of
from engine.model import DrawingError, build
from tests.support import LOOK

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:24").split(":"))


def step(on, words, **more):
    return {"on": on, "say": words, **more}


def role(name, owner, **more):
    return {"name": name, "facts": {"Owner": [owner, "you said"]}, **more}


BEGIN = [
    step("buyer > shop", "The customer sends an order."),
    step("shop > book", "The shop saves the order."),
    step("shop > clerk", "The shop asks for a check."),
    step("clerk", "The clerk checks the credit."),
]
ORDER = {
    "title": "Order to money",
    "look": LOOK,
    "parts": {
        "buyer": {"name": "Customer", "is": "person", "outside": True},
        "shop": role("Web shop", "Sales"),
        "book": role("Order book", "Sales", **{"is": "store"}),
        "clerk": role("Credit clerk", "Finance", **{"is": "person"}),
        "packer": role("Packer", "Warehouse", **{"is": "person"}),
        "stock": role("Stock list", "Warehouse"),
        "driver": role("Driver", "Delivery", **{"is": "person"}),
        "bill": role("Invoices", "Finance"),
    },
    "links": {
        "buyer > shop": "order",
        "shop > book": "saves",
        "shop > clerk": "asks",
        "clerk > shop": "says",
        "clerk > stock": "releases",
        "packer > driver": "parcel",
        "driver > buyer": "parcel",
        "shop > buyer": "answer",
    },
    "runs": {
        "paid": {
            "name": "The order is paid",
            "steps": [
                *BEGIN,
                step("clerk > stock", "The clerk releases the order."),
                {
                    "together": [
                        step("packer", "The packer packs the goods."),
                        step("bill", "The system writes the invoice."),
                    ]
                },
                step("packer > driver", "The packer hands over the parcel."),
                step("driver > buyer", "The driver delivers the parcel."),
                step("buyer > shop", "The customer pays."),
            ],
        },
        "refused": {
            "name": "The order is refused",
            "steps": [
                *BEGIN,
                step("clerk > shop", "The clerk says no."),
                step("shop > buyer", "The shop tells the customer why."),
            ],
        },
        "back": {
            "name": "Something is missing",
            "steps": [
                *BEGIN,
                step("clerk > shop", "The clerk names what is missing."),
                step("shop > buyer", "The shop asks the customer again."),
                step("buyer > shop", "The customer sends the rest."),
                BEGIN[2],
            ],
        },
    },
    "processes": {
        "order": {
            "name": "From order to money",
            "runs": ["paid", "refused", "back"],
            "asks": {
                "clerk": {"say": "Is the credit fine?", "ways": {"paid": "yes", "refused": "no"}}
            },
        }
    },
}


def order(**more):
    """The process with five roles, a no and a way back."""
    data = deepcopy(ORDER)
    data["processes"]["order"].update(more)
    return data


def small(steps, runs=("a",), **more):
    """A process from short runs: {run id: words of its steps}, all done by one part."""
    data = {
        "title": "T",
        "look": LOOK,
        "parts": {"p": "P", "q": "Q"},
        "links": {"p > q": "x"},
        "runs": {id_: {"name": id_, "steps": steps[id_]} for id_ in runs},
        "processes": {"one": {"name": "One", "runs": list(runs), **more}},
    }
    return build(data)


def words(*all_):
    return [step("p", f"{one}.") for one in all_]


def flow(drawing):
    return flow_of(next(iter(drawing.more["processes"].values())), drawing)


def kinds(one):
    return [node.kind for node in one.nodes.values()]


def goes(one):
    """The arrows as words, without the ones from a start or to an end."""

    def name(id_):
        return one.nodes[id_].say or one.nodes[id_].kind

    return {(name(arrow.start), name(arrow.end)) for arrow in one.arrows}


def random_process(seed):
    """Runs that share some steps, part, meet again, come back, and go several ways at once."""
    pick = random.Random(seed)
    roles = pick.randint(1, 7)
    size = pick.randint(roles, roles + 5)
    marks = ("person", "work", "work", "screen", "queue", "store")
    parts = {
        f"p{i}": role(
            f"Role {i}", f"Team {i % roles}", **{"is": pick.choice(marks)}, outside=i % 9 == 8
        )
        for i in range(size)
    }
    links = {}

    def one():
        a, b = pick.randrange(size), pick.randrange(size)
        does = pick.choice(("checks", "sends", "signs", "reads the whole of", "calls about"))
        said = f"Role {a} {does} {pick.choice(('the form', 'the numbers of last month', 'it'))}."
        if a == b or pick.random() < 0.3:
            return step(f"p{a}", said)
        links.setdefault(f"p{a} > p{b}", "x")
        return step(f"p{a} > p{b}", said)

    def some(count):
        out = []
        for _ in range(count):
            if pick.random() < 0.12:
                ways = [
                    [one() for _ in range(pick.randint(1, 3))] for _ in range(pick.randint(2, 4))
                ]
                out.append({"together": ways, "wait": pick.choice(("all", "all", "first"))})
            else:
                out.append(one())
        return out

    runs = {"r0": {"name": "The main run", "steps": some(pick.randint(1, 14))}}
    for n in range(1, pick.randint(1, 6)):
        base = runs[pick.choice(list(runs))]["steps"]
        cut, how = pick.randint(0, len(base)), pick.random()
        rest = base[pick.randint(0, len(base)) :] if 0.4 < how < 0.8 else []
        rest = [base[pick.randint(0, max(0, cut - 1))]] if how >= 0.8 else rest
        steps = base[:cut] + some(pick.randint(0, 4)) + rest
        runs[f"r{n}"] = {"name": f"Run number {n} of them", "steps": steps or base}
    asks = {
        part: {
            "say": pick.choice(("Is it fine?", "Does somebody have to look at it once more?")),
            "ways": {run: pick.choice(("yes", "something is missing")) for run in runs},
        }
        for part in parts
        if pick.random() < 0.4
    }
    process = {"name": "Work", "runs": list(runs), "asks": asks}
    return {
        **{"title": f"Process {seed}", "look": LOOK, "parts": parts, "links": links},
        **{"runs": runs, "processes": {"p": process}},
    }


class Merging(unittest.TestCase):
    def test_one_run_is_one_way(self):
        one = flow(small({"a": words("x", "y", "z")}))
        self.assertEqual(kinds(one), [START, STEP, STEP, STEP, END])
        self.assertTrue(all(arrow.main for arrow in one.arrows))

    def test_the_same_steps_are_one_path_and_a_question_stands_where_they_part(self):
        runs = {"a": words("x", "y", "z"), "b": words("x", "n", "z")}
        one = flow(small(runs, runs, asks={"p": {"say": "Fine?", "ways": {"a": "yes"}}}))
        want = {("x.", "Fine?"), ("Fine?", "y."), ("Fine?", "n."), ("y.", "z."), ("n.", "z.")}
        self.assertLessEqual(want, goes(one))
        self.assertEqual(kinds(one).count(STEP), 4)
        named = {one.nodes[a.end].say: a.name for a in one.arrows if a.name}
        self.assertEqual(
            named, {"y.": "yes", "n.": "b"}, "A way without a word has its run's name."
        )

    def test_a_run_that_comes_back_is_a_loop(self):
        runs = {"a": words("x", "y", "z"), "b": words("x", "y", "again", "x")}
        one = flow(small(runs, runs))
        self.assertIn(("again.", "x."), goes(one))
        self.assertEqual(kinds(one).count(END), 1, "The others say how it ends.")
        self.assertEqual(kinds(one).count(STEP), 4)

    def test_other_words_are_another_step_and_the_last_dot_is_not(self):
        runs = {"a": words("x"), "b": [step("p", "X")], "c": words("other")}
        one = flow(small(runs, runs))
        self.assertEqual(kinds(one).count(STEP), 2)
        self.assertEqual(kinds(one).count(START), 2)

    def test_ways_at_the_same_time_begin_and_meet_at_a_plus(self):
        ways = {"together": [step("p", "one."), words("two", "three")]}
        one = flow(small({"a": [*words("x"), ways, *words("z")]}))
        self.assertEqual(kinds(one).count(ALL), 2)
        self.assertNotIn(ASK, kinds(one))

    def test_a_question_inside_of_one_way_goes_back_to_the_same_plus(self):
        def ways(*second):
            return [{"together": [step("p", "one."), words("two", *second)]}, *words("z")]

        one = flow(small({"a": ways("fine"), "b": ways("wrong", "mended")}, ("a", "b")))
        self.assertEqual(sorted(kinds(one)).count(ALL), 2)
        self.assertEqual(kinds(one).count(ASK), 1)

    def test_a_question_after_a_plus_has_a_diamond_of_its_own(self):
        both = {"together": [step("p", "one."), step("q", "two.")]}
        one = flow(small({"a": [both, *words("y")], "b": [both, *words("n")]}, ("a", "b")))
        self.assertEqual((kinds(one).count(ALL), kinds(one).count(ASK)), (2, 1))

    def test_two_questions_at_one_part(self):
        runs = {
            "a": words("x", "y", "z"),
            "b": words("x", "n"),
            "c": words("x", "y", "late"),
        }
        one = flow(small(runs, runs, asks={"p": "First?", "p #2": "Second?"}))
        said = [node.say for node in one.nodes.values() if node.kind == ASK]
        self.assertEqual(said, ["First?", "Second?"])

    def test_a_store_does_no_steps(self):
        one = flow(build(order()))
        node = next(n for n in one.nodes.values() if n.say == "The shop saves the order.")
        self.assertEqual((node.part, node.store), ("shop", "book"))


def notes_of(drawing):
    return notes(drawing, compose(drawing))


class Reading(unittest.TestCase):
    def test_what_is_wrong_stops_everything(self):
        for wrong in (
            {"runs": []},
            {"runs": ["paid", "paid"]},
            {"runs": [["paid"]]},
            {"runs": ["gone"]},
            {"asks": {"gone": "Is it?"}},
            {"asks": {"clerk": {"ways": {}}}},
            {"asks": {"clerk": {"say": "Is it?", "ways": {"gone": "x"}}}},
            {"asks": ["clerk"]},
        ):
            with self.subTest(wrong), self.assertRaises(DrawingError):
                build(order(**wrong))


class Placing(unittest.TestCase):
    def test_the_main_way_stays_straight_in_its_lane(self):
        runs = {"a": words("x", "y", "z", "end"), "b": words("x", "n"), "c": words("x", "m", "o")}
        drawing = small(runs, runs)
        sheet = sheet_of(drawing.more["processes"]["one"], drawing)
        for n, arrow in enumerate(sheet.flow.arrows):
            if arrow.main:
                self.assertEqual(len(sheet.lines[n]), 2)


if __name__ == "__main__":
    unittest.main()
