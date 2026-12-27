# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Several runs as one process: what is merged, where it stands, and what the check finds."""

import os
import random
import re
import unittest
import xml.etree.ElementTree as xml
from copy import deepcopy

from engine.change import change
from engine.check import notes, problems
from engine.compare import compare, say
from engine.compose import compose
from engine.flow import ALL, ASK, END, START, STEP, flow_of
from engine.flow_check import sheet_problems
from engine.flow_place import sheet_of
from engine.look import full_look
from engine.model import DrawingError, build
from engine.place import Box
from engine.signs import paint_process
from engine.views import views_of
from formats.page import to_page
from tests.support import LOOK, example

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

    def test_the_first_one_is_enough_has_no_second_plus(self):
        race = {"together": [step("p", "one."), step("q", "two.")], "wait": "first"}
        for after in ((), words("z")):
            drawing = small({"a": [*words("x"), race, *after]})
            one = flow(drawing)
            self.assertEqual(kinds(one).count(ALL), 1)
            self.assertIn("The first one is enough.", [n.say for n in one.nodes.values()])
            self.assertTrue(any("have none for ways" in line for line in notes_of(drawing)))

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

    def test_a_question_that_nobody_wrote_is_a_note(self):
        said = " ".join(notes_of(build(order(asks={"buyer": "Really?"}))))
        self.assertIn("nobody said what is asked at Credit clerk", said)
        self.assertIn('a question for "buyer", but the runs don\'t part there', said)

    def test_someone_outside_who_does_no_step_is_named(self):
        data = small({"a": words("x", "y")}).source
        data["parts"]["bank"] = {"name": "Bank", "outside": True}
        data["links"]["q > bank"] = "tells"
        data["runs"]["a"]["steps"].append({"on": "q > bank", "say": "Q tells the bank."})
        self.assertIn("Bank does no step", " ".join(notes_of(build(data))))

    def test_a_typing_mistake_is_named(self):
        data = order()
        next(iter(data["processes"].values()))["ask"] = {}
        self.assertIn("do nothing: ask.", " ".join(notes_of(build(data))))

    def test_a_message_needs_a_step_at_each_end(self):
        runs = {"a": words("x", "y"), "b": words("x", "n")}
        data = small(runs, runs).source
        data["parts"]["q"] = {"name": "Q", "outside": True}
        data["runs"]["a"]["steps"][1]["on"] = data["runs"]["b"]["steps"][1]["on"] = "q"
        said = " ".join(notes_of(build(data)))
        self.assertIn("without a step at each end", said)

    def test_a_change_and_what_it_says(self):
        old = order()
        new, said = change(old, {"processes": {"order": {"runs": ["paid", "back"]}}})
        self.assertEqual(said, ["processes: changed order"])
        new["processes"]["order"]["asks"]["clerk"] = "Can they pay?"
        found = say(compare(build(old), build(new)))
        self.assertEqual(
            found,
            [
                "Changed: From order to money: runs were paid, refused, back, now paid, back; the "
                'question at clerk was "Is the credit fine?", now "Can they pay?".'
            ],
        )


class Placing(unittest.TestCase):
    def test_a_process_with_five_roles_a_no_and_a_way_back(self):
        drawing = build(order())
        sheet = sheet_of(drawing.more["processes"]["order"], drawing)
        self.assertEqual(sheet_problems(sheet, drawing), [])
        self.assertEqual(
            {lane.name for lane in sheet.lanes},
            {"Customer", "Sales", "Finance", "Warehouse", "Delivery"},
        )
        self.assertEqual(len(sheet.pools), 2, "Somebody else has a frame of their own.")
        self.assertEqual(problems(drawing, compose(drawing)), [])

    def test_the_main_way_stays_straight_in_its_lane(self):
        runs = {"a": words("x", "y", "z", "end"), "b": words("x", "n"), "c": words("x", "m", "o")}
        drawing = small(runs, runs)
        sheet = sheet_of(drawing.more["processes"]["one"], drawing)
        for n, arrow in enumerate(sheet.flow.arrows):
            if arrow.main:
                self.assertEqual(len(sheet.lines[n]), 2)

    def test_random_processes_pass_every_check(self):
        for seed in range(FIRST, LAST):
            with self.subTest(seed=seed):
                drawing = build(random_process(seed))
                sheet = sheet_of(drawing.more["processes"]["p"], drawing)
                self.assertEqual(sheet_problems(sheet, drawing), [])


class Check(unittest.TestCase):
    """The check finds what the placing never does."""

    def setUp(self):
        self.drawing = build(order())
        self.sheet = sheet_of(self.drawing.more["processes"]["order"], self.drawing)
        steps = [id_ for id_, node in self.sheet.flow.nodes.items() if node.kind == STEP]
        self.one, self.two = (self.sheet.spots[id_] for id_ in steps[:2])

    def found(self):
        return " ".join(sheet_problems(self.sheet, self.drawing))

    def test_a_box_on_another_one(self):
        self.two.box = Box(self.one.box.x + 20, self.one.box.y, self.two.box.w, self.two.box.h)
        self.assertIn("covers", self.found())

    def test_an_arrow_through_a_box_and_one_on_another_arrow(self):
        x, y = self.two.middle
        self.sheet.lines[0] = [(x - 300, y), (x + 300, y)]
        self.sheet.lines[1] = [(x - 200, y), (x + 200, y)]
        said = self.found()
        for words_ in ("goes through", "share a piece of line", "doesn't touch"):
            self.assertIn(words_, said)

    def test_a_missing_arrow_a_missing_step_and_words_that_are_cut(self):
        del self.sheet.lines[0]
        next(n for n in self.sheet.flow.nodes.values() if n.kind == STEP).at = {}
        self.one.lines = ["This line is much longer than the box that it stands in, and it goes on"]
        said = self.found()
        for words_ in ("no way found", "not every step", "bigger than its box"):
            self.assertIn(words_, said)

    def test_too_many_ways_at_one_question(self):
        runs = {f"r{n}": words("x", f"way {n}") for n in range(7)}
        drawing = small(runs, runs)
        said = problems(drawing, compose(drawing))
        self.assertTrue(any("7 ways begin" in line for line in said), said)


class Picture(unittest.TestCase):
    def test_every_step_and_symbol_is_there_once(self):
        drawing = build(order())
        process = drawing.more["processes"]["order"]
        svg = paint_process(drawing, process, full_look(LOOK))
        xml.fromstring(svg)
        nodes = flow_of(process, drawing).nodes.values()
        self.assertEqual(svg.count('<g class="row"'), sum(n.kind == STEP for n in nodes))
        self.assertEqual(svg.count('<g class="knot"'), sum(n.kind != STEP for n in nodes))
        said = " ".join(re.findall(r">([^<]+)</text>", svg))
        for part in ("Is the credit fine?", "yes", "Order book", "Finance", "BPMN 2.0.2"):
            self.assertIn(part, said)

    def test_a_look_gives_colours_and_never_another_shape(self):
        drawing = build(order())
        process = drawing.more["processes"]["order"]

        def shapes(**more):
            svg = paint_process(drawing, process, full_look({**LOOK, **more}))
            return re.findall(r'<(\w+) (?:class="box" )?x="([\d.]+)" y="([\d.]+)"', svg)

        plain = shapes(edge="line")
        for more in ({"shape": "cut"}, {"edge": "double"}, {"fills": ["#FFD84D", "#A9DDF3"]}):
            self.assertEqual(shapes(**more, side="plain"), plain)

    def test_a_drawing_without_a_process_stays_as_it_is(self):
        drawing = build({**example("shop"), "edit": False})
        self.assertEqual(views_of(drawing), ["steps", "lanes"])
        self.assertNotIn('data-view="process"', to_page(drawing, compose(drawing)))

    def test_the_page_has_the_process_and_its_steps_say_which_runs_they_are(self):
        drawing = build(order())
        page = to_page(drawing, compose(drawing))
        self.assertIn('data-view="process" data-item="order"', page)
        self.assertIn('data-at="paid:2 refused:2 back:2,7"', page)


if __name__ == "__main__":
    unittest.main()
