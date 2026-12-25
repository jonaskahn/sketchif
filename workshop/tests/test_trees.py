# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Trees and counts: numbers that add up, causes, questions, and who owns what."""

import io
import json
import os
import random
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import sketchif
from engine.causes import NO, OPEN, YES, causes_of, follow, smallest, tell
from engine.check import notes, problems
from engine.compare import compare, say
from engine.compose import compose
from engine.counts import share_facts
from engine.look import full_look
from engine.measure import crossings
from engine.model import DrawingError, build
from engine.paint import paint
from engine.place import SIZES
from engine.redline import redline, together
from engine.sources import FOUND, look_up
from engine.tree import Tree
from formats.drawio import to_drawio
from formats.mermaid import to_mermaid
from formats.page import to_page
from tests.support import KINDS, LOOK, NAMES, ROOT

FIRST, LAST = (int(n) for n in os.environ.get("SYSTEMS", "0:24").split(":"))
ANSWERS = ("", "yes", "no", "only on Mondays", "40 %")


def made(parts, links, **more):
    """A drawing from short forms. A name alone is enough for a part."""
    return build({"title": "T", "look": LOOK, "parts": parts, "links": links, **more})


def wrong(drawing):
    return problems(drawing, compose(drawing))


def said(drawing):
    return "\n".join(notes(drawing, compose(drawing)))


def random_tree(seed, more=0):
    """The data of a tree with 3 to 28 parts. With `more`, some hang below several others."""
    pick = random.Random(seed)
    size, tops, near = pick.randint(3, 28), pick.choice((1, 1, 1, 2)), pick.choice((2, 5, 9))
    parts = {
        f"p{i}": {"name": f"{pick.choice(NAMES)} {i}", "kind": pick.choice(KINDS)}
        for i in range(size)
    }
    links = {
        f"p{pick.randrange(max(0, i - near), i)} > p{i}": pick.choice(ANSWERS)
        for i in range(tops, size)
    }
    for _ in range(more):
        a, b = pick.sample(range(size), 2)
        links.setdefault(f"p{a} > p{b}", pick.choice(ANSWERS))
    return {"title": f"Tree {seed}", "shape": "tree", "parts": parts, "links": links}


# The numbers of a published PRISMA 2020 drawing: ILCOR, CoSTR, "Figure 1 PRISMA diagram",
# https://costr.ilcor.org/assets/images/photos/Figure-1-PRISMA-diagram.pdf, read on 31 December
# 2026. The last box there has 15 studies and 2 systematic reviews, so 17 reports in all.
REVIEW = {
    "parts": {
        "found": {"name": "Records found", "count": 6444},
        "twins": {"name": "Taken out before", "count": 1920},
        "screened": {"name": "Records read", "count": 4524},
        "off": {"name": "Records left out", "count": 4472},
        "sought": {"name": "Reports asked for", "count": 52},
        "missing": {"name": "Reports not found", "count": 0},
        "read": {"name": "Reports read", "count": 52},
        "out": {"name": "Reports left out"},
        "in": {"name": "In the review", "count": 17},
    },
    "links": {
        "found > screened": {},
        "found > twins": {"why": {"The same record twice": 1920}},
        "screened > sought": {},
        "screened > off": {"why": []},
        "sought > read": {},
        "sought > missing": {"why": []},
        "read > in": {},
        "read > out": {
            "count": [35, "figure 1"],
            "why": {
                "Wrong people": 3,
                "Wrong treatment": 8,
                "Wrong comparison": 6,
                "Wrong kind of study": 7,
                "A comment": 2,
                "Only a short text of a talk": 9,
            },
        },
    },
}


class Counts(unittest.TestCase):
    def test_a_published_review_adds_up(self):
        drawing = made(**REVIEW)
        self.assertEqual(wrong(drawing), [])
        self.assertEqual(drawing.parts["out"].tally.number, 35)
        self.assertIn("Nobody said why they left: Records left out.", said(drawing))

    def test_every_wrong_number_is_found(self):
        def after(part, count):
            parts = {**REVIEW["parts"], part: {**REVIEW["parts"][part], "count": count}}
            return wrong(made(parts, REVIEW["links"]))

        self.assertEqual(
            after("screened", 4520),
            [
                "Records found has 6,444, but only 6,440 go on. 4 are missing.",
                "Records read has 4,520, but 4,524 go on. That is 4 too many.",
            ],
        )
        self.assertEqual(
            after("in", 15), ["Reports read has 52, but only 50 go on. 2 are missing."]
        )
        links = {**REVIEW["links"], "found > twins": {"why": {"The same record twice": 1900}}}
        self.assertEqual(
            wrong(made(REVIEW["parts"], links)),
            ["The reasons of Taken out before add up to 1,900, but 1,920 left."],
        )

    def test_two_ways_into_one_box(self):
        parts = {"mail": "By mail", "phone": "By phone", "all": {"name": "All", "count": 30}}
        good = made(parts, {"mail > all": {"count": 12}, "phone > all": {"name": "x", "count": 18}})
        self.assertEqual(wrong(good), [])
        self.assertEqual([link.words for link in good.links.values()], ["12", "x, 18"])
        bad = made(parts, {"mail > all": {"count": 12}, "phone > all": {"count": 17}})
        self.assertEqual(wrong(bad), ["All has 30, but only 29 come in. 1 is missing."])
        both = made({**parts, "all": "All"}, {"mail > all": {"count": 1}, "phone > all": "x"})
        self.assertIsNone(both.parts["all"].tally)

    def test_a_gap_is_said_and_never_filled(self):
        drawing = made(
            {"a": {"name": "Start", "count": [9, "p. 1"]}, "b": "Rest", "c": {"name": "Left"}},
            {"a > b": {"count": []}, "a > c": {"count": [4, "p. 1"], "why": {"No": 3, "Ill": []}}},
        )
        self.assertEqual(wrong(drawing), [])
        self.assertIsNone(drawing.parts["b"].tally.number)
        self.assertIn("Not known: a > b: How many; a > c: How many, Ill.", said(drawing))
        # What is known already is too much, whatever the gap is.
        more = made(
            {"a": {"name": "Start", "count": 9}, "b": "Rest", "c": "Left"},
            {"a > b": {"count": []}, "a > c": {"count": 10}},
        )
        self.assertEqual(wrong(more), ["Start has 9, but 10 go on. That is 1 too many."])

    def test_a_number_is_looked_up_like_a_fact(self):
        drawing = made({"a": {"name": "A", "count": [6444, "report.md"]}}, {})
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "report.md").write_text("We found 6,444 records.\n", "utf-8")
            self.assertEqual([one.result for one in look_up(drawing, Path(folder))], [FOUND])

    def test_what_nobody_can_read_stops(self):
        for field, value in (("count", "many"), ("count", -1), ("count", True), ("count", 1.5)):
            with self.assertRaises(DrawingError):
                made({"a": {"name": "A", field: value}}, {})
        for field, value in (("why", "tired"), ("why", {"x": "y"}), ("share", "half")):
            with self.assertRaises(DrawingError):
                made({"a": "A", "b": "B"}, {"a > b": {field: value}})

    def test_a_comparison_says_the_new_number(self):
        before = made({"a": "A", "b": "B"}, {"a > b": {"count": 9, "why": {"No": 9}}})
        after = made({"a": "A", "b": "B"}, {"a > b": {"count": 1200, "why": []}})
        self.assertEqual(
            say(compare(before, after)),
            ["Changed: A to B: count was 9, now 1,200; why was No 9, now not known."],
        )


class Placing(unittest.TestCase):
    def test_a_real_tree_has_no_crossing(self):
        for seed in range(FIRST, LAST):
            drawing = build(random_tree(seed))
            sheet, tree = compose(drawing), Tree(drawing)
            self.assertEqual(problems(drawing, sheet), [], f"tree {seed}")
            self.assertEqual(crossings(sheet.lines), [], f"tree {seed}")
            self.assertEqual(sheet.keys, {}, f"tree {seed}")
            middle = {id_: box.middle[0] for id_, box in sheet.boxes.items()}
            for id_, below in tree.below.items():
                if below:
                    ends = [middle[other] for other in below]
                    self.assertEqual(middle[id_], (ends[0] + ends[-1]) / 2, f"tree {seed}")
                    self.assertEqual(ends, sorted(ends), f"tree {seed}")

    def test_several_boxes_above_one_work_too(self):
        for seed in range(FIRST, LAST):
            drawing = build(random_tree(seed, 1 + seed % 4))
            self.assertEqual(problems(drawing, compose(drawing)), [], f"tree {seed}")

    def test_a_chain_goes_straight_down_below_a_box_with_several_above(self):
        parts = {"ask": "Does it work?", "boss": "Does the boss agree?", "do": "Do it first"}
        links = {"ask > do": "nothing against it", "ask > boss": "only sometimes", "ask > no": "no"}
        links |= {"boss > do": "yes", "boss > no": "no", "do > then": {}, "then > last": {}}
        parts |= {"then": "Then the next thing", "last": "The last thing", "no": "Never"}
        drawing = made(parts, links, shape="tree")
        sheet = compose(drawing)
        middle = {id_: box.middle[0] for id_, box in sheet.boxes.items()}
        self.assertEqual(problems(drawing, sheet), [])
        self.assertEqual({middle["do"], middle["then"]}, {middle["last"]})
        self.assertEqual(middle["ask"], middle["boss"])

    def test_saved_places_give_the_same_drawing(self):
        for seed in range(FIRST, min(LAST, FIRST + 12)):
            data = random_tree(seed, seed % 3)
            before = compose(build(data))
            data["places"] = {id_: [box.x, box.y] for id_, box in before.boxes.items()}
            after = compose(build(data))
            self.assertEqual(after.boxes, before.boxes)
            self.assertEqual((after.lines, after.labels), (before.lines, before.labels))

    def test_a_new_part_moves_nothing(self):
        for seed in range(FIRST, min(LAST, FIRST + 12)):
            data = random_tree(seed)
            before = compose(build(data)).boxes
            data["places"] = {id_: [box.x, box.y] for id_, box in before.items()}
            data["sizes"] = SIZES  # as in a page, whose places are never stretched
            data["parts"]["new"] = {"name": "Something with a very long name", "kind": "store"}
            data["links"]["p1 > new"] = "perhaps"
            drawing = build(data)
            sheet = compose(drawing)
            now = {id_: (sheet.boxes[id_].x, sheet.boxes[id_].y) for id_ in before}
            self.assertEqual(now, {id_: (box.x, box.y) for id_, box in before.items()})
            self.assertEqual(problems(drawing, sheet), [], f"tree {seed}")

    def test_who_left_stands_beside_the_step(self):
        drawing = made(**REVIEW, shape="tree")
        boxes = compose(drawing).boxes
        for step, left in (("found", "twins"), ("screened", "off"), ("read", "out")):
            self.assertEqual(boxes[left].y, boxes[step].y)
            self.assertGreater(boxes[left].x, boxes[step].right)
        way = [boxes[id_].middle[0] for id_ in ("found", "screened", "sought", "read", "in")]
        self.assertEqual(len(set(way)), 1)

    def test_groups_are_rows_or_branches(self):
        def grouped(**groups):
            data = random_tree(0)
            data["parts"] = {id_: {"name": id_, **groups.get(id_, {})} for id_ in "abcdef"}
            data["links"] = {f"{a} > {b}": "" for a, b in ("ab", "ac", "bd", "be", "cf")}
            data["groups"] = {"one": "One", "two": "Two"}
            drawing = build(data)
            return drawing, compose(drawing)

        one, two = {"in": "one"}, {"in": "two"}
        for groups in (
            {"b": one, "c": one, "d": two, "e": two, "f": two},
            {"b": one, "d": one, "e": one, "c": two, "f": two},
        ):
            drawing, sheet = grouped(**groups)
            self.assertTrue(sheet.bundles)
            self.assertEqual(problems(drawing, sheet), [])
        drawing, sheet = grouped(a=one, b=two, d=one, f=two)
        self.assertFalse(sheet.bundles)
        self.assertEqual(problems(drawing, sheet), [])
        self.assertIn("The groups cut through the tree", " ".join(notes(drawing, sheet)))


class OnTheBox(unittest.TestCase):
    def drawn(self, **look):
        drawing = made(**REVIEW)
        sheet = compose(drawing)
        return sheet, paint(drawing, sheet, full_look({**LOOK, **look}))

    def test_the_numbers_end_in_one_line_and_the_reasons_stand_below(self):
        sheet, svg = self.drawn()
        ends = set(re.findall(r'<text x="([\d.]+)"[^>]*text-anchor="end"[^>]*>([\d,]+)<', svg))
        self.assertIn((f"{sheet.boxes['found'].right - 16}", "6,444"), ends)
        self.assertIn(">Wrong kind of study<", svg)
        self.assertIn(">Reasons not known<", svg)
        self.assertNotIn(">6,444<", re.sub(r'<g class="parts">.*', "", svg))

    def test_a_look_without_icons_has_room_too(self):
        svg = self.drawn(side="none")[1]
        self.assertIn('class="reasons" transform="translate(-40 0)"', svg)


class Questions(unittest.TestCase):
    PARTS = {
        "on": {"name": "Does it switch on?", "is": "question"},
        "wet": {"name": "Was it wet?", "is": "question"},
        "dry": "Dry it",
        "sell": "Sell it",
    }
    LINKS = {"on > sell": "yes", "on > wet": "no", "wet > dry": "yes", "wet > sell": "no"}

    def test_every_answer_leads_to_an_end(self):
        drawing = made(self.PARTS, self.LINKS, shape="tree")
        self.assertEqual(wrong(drawing), [])
        svg = paint(drawing, compose(drawing), full_look(LOOK))
        self.assertIn(">a question<", svg)
        self.assertIn('{"Was it wet?"}', to_mermaid(drawing))
        to_drawio(drawing, compose(drawing), full_look(LOOK))

    def test_what_is_missing_is_found(self):
        def without(*keys, **more):
            links = {key: name for key, name in self.LINKS.items() if key not in keys}
            return wrong(made(self.PARTS, {**links, **more.get("links", {})}))

        self.assertEqual(without("wet > sell"), ["Was it wet? is a question with only one answer."])
        self.assertEqual(
            without("wet > sell", "wet > dry"),
            ["Was it wet? is a question, but no answer leads on from it."],
        )
        self.assertEqual(
            without(links={"wet > sell": "yes", "on > wet": {}}),
            [
                "Which answer leads from Does it switch on? to Was it wet?? "
                "Write it as the name of the link.",
                'Was it wet? has the answer "yes" more than once.',
            ],
        )

    def test_a_way_that_never_ends_is_found(self):
        links = {"on > wet": "no", "on > dry": "yes", "wet > on": "yes", "wet > dry": "no"}
        parts = {id_: self.PARTS[id_] for id_ in ("on", "wet", "dry")}
        self.assertEqual(wrong(made(parts, links)), [])
        self.assertEqual(
            wrong(made(parts, {**links, "dry > wet": "again"})),
            ["No answer ever comes to an end from here: Does it switch on?; Was it wet?."],
        )


# The fault tree of a shutdown system, retold from Marvin Rausand, "Reliability of Safety-Critical
# Systems", chapter 5, NTNU, https://ntnu.edu/documents/624876/1277046207/, read on 31 December
# 2026.
# Its smallest groups of causes stand there too.
SHUTDOWN = {
    "parts": {
        "top": {"name": "Pressure gets too high", "needs": "any"},
        "blind": {"name": "No signal", "needs": 2},
        "pt1": "Sensor 1 fails",
        "pt2": "Sensor 2 fails",
        "pt3": "Sensor 3 fails",
        "logic": "Controller fails",
        "open": {"name": "Pipe stays open", "needs": "all"},
        "v1": "Valve 1 stays open",
        "v2": "Valve 2 stays open",
    },
    "links": {
        **{f"{one} > top": "" for one in ("blind", "logic", "open")},
        **{f"pt{n} > blind": "" for n in (1, 2, 3)},
        **{f"v{n} > open": "" for n in (1, 2)},
    },
}


def random_causes(seed):
    """A tree of causes where some causes stand below several boxes, and some gates aren't known."""
    pick = random.Random(seed)
    size, bottom = pick.randint(2, 7), pick.randint(3, 8)
    parts = {f"g{n}": {"name": f"Fault {n}"} for n in range(size)}
    parts |= {f"c{n}": {"name": f"Cause {n}"} for n in range(bottom)}
    links = {}
    for n in range(size):
        lower = [*(f"g{m}" for m in range(n + 1, size)), *(f"c{m}" for m in range(bottom))]
        some = pick.sample(lower, pick.randint(2, min(4, len(lower))))
        links |= {f"{one} > g{n}": "" for one in some}
        if n == 0 or pick.random() < 0.9:
            parts[f"g{n}"]["needs"] = pick.choice(["all", "any", pick.randint(1, len(some))])
    return {"title": f"Causes {seed}", "shape": "tree", "parts": parts, "links": links}


class Causes(unittest.TestCase):
    def test_a_published_tree_has_its_smallest_groups(self):
        drawing = made(**SHUTDOWN, shape="tree")
        self.assertEqual(wrong(drawing), [])
        groups, size = smallest(drawing, "top")
        self.assertIsNone(size)
        self.assertEqual(
            [sorted(one) for one in groups],
            [["logic"], ["pt1", "pt2"], ["pt1", "pt3"], ["pt2", "pt3"], ["v1", "v2"]],
        )
        lines = tell(drawing, "top")
        self.assertEqual(lines[1:3], ["1: Controller fails", "2: Sensor 1 fails + Sensor 2 fails"])

    def test_the_groups_are_what_happens_at_the_top(self):
        for seed in range(FIRST, LAST):
            drawing = build(random_causes(seed))
            causes = causes_of(drawing)
            bottom = [id_ for id_, some in causes.items() if not some]
            groups, _ = smallest(drawing, "g0")
            sure = all("needs" in drawing.parts[id_].more for id_ in causes if causes[id_])
            for n in range(1 << len(bottom)) if sure else ():
                off = {id_ for i, id_ in enumerate(bottom) if n >> i & 1}
                happens = follow(drawing, off)["g0"] == YES
                self.assertEqual(happens, any(one <= off for one in groups), f"causes {seed}")

    def test_random_trees_of_causes_can_be_drawn(self):
        for seed in range(FIRST, LAST):
            for shape in ("tree", "wide"):
                drawing = build({**random_causes(seed), "shape": shape})
                self.assertEqual(problems(drawing, compose(drawing)), [], f"{shape} {seed}")

    def test_a_shared_cause_ends_at_the_sign(self):
        """An arrow into the box itself says that this cause alone is enough."""
        for seed in range(FIRST, LAST):
            tree = build(random_causes(seed))
            sheet = compose(tree)
            signs = {id_ for id_, part in tree.parts.items() if "needs" in part.more}
            for key, line in sheet.lines.items():
                if tree.links[key].end in signs:
                    box = sheet.boxes[tree.links[key].end]
                    self.assertEqual(line[-1], (int(box.middle[0]), box.bottom), (seed, key))
            key = next(key for key in tree.links if tree.links[key].end in signs)
            box = sheet.boxes[tree.links[key].end]
            sheet.lines[key] = [*sheet.lines[key][:-1], (box.x, int(box.middle[1]))]
            self.assertIn("doesn't end at the sign", " ".join(problems(tree, sheet)))

    def test_what_nobody_said_is_never_guessed(self):
        parts = {**SHUTDOWN["parts"], "blind": "No signal"}
        links = {**SHUTDOWN["links"]}
        drawing = made(parts, links)
        self.assertEqual(follow(drawing, {"pt1"})["top"], OPEN)
        self.assertEqual(follow(drawing, {"v1"})["top"], NO)
        self.assertEqual(follow(drawing, {"pt1", "logic"})["top"], YES)
        self.assertIn("if one is enough: No signal.", said(drawing))
        self.assertIn("so each counts as one: No signal.", tell(drawing, "top")[-1])

    def test_what_cannot_be_true_is_found(self):
        def after(parts=(), links=()):
            parts = {**SHUTDOWN["parts"], **dict(parts)}
            return wrong(made(parts, {**SHUTDOWN["links"], **dict(links)}))

        four = {"blind": {"name": "No signal", "needs": 4}}
        self.assertEqual(after(four), ["No signal needs 4 causes, but it has only 3."])
        alone = after({"x": "Lightning"}, {"x > logic": ""})
        self.assertTrue(alone[0].startswith("Controller fails has only one cause."))
        self.assertEqual(
            after({"logic": {"name": "Controller fails", "needs": "any"}}),
            ['Controller fails has "needs", but no arrow leads into it.'],
        )
        self.assertIn(
            "These cause each other in a circle: "
            "Pressure gets too high > No signal > Pressure gets too high.",
            after(links={"top > blind": ""}),
        )
        for needs in ("some", 0, True, 1.5):
            with self.assertRaises(DrawingError):
                after({"open": {"name": "x", "needs": needs}})

    def test_a_cause_that_nobody_explained(self):
        text = said(made(**SHUTDOWN))
        self.assertIn("Causes that nobody explained: Controller fails; ", text)
        self.assertIn("; and 1 more.", text)

    def test_the_list_has_an_end(self):
        def of(needs, count):
            parts = {"top": {"name": "Top", "needs": needs}}
            parts |= {f"c{n}": f"C{n}" for n in range(count)}
            return tell(made(parts, {f"c{n} > top": "" for n in range(count)}), "top")

        self.assertRegex(of(6, 24)[-1], "^There are more with over . causes each, too many to work")
        self.assertEqual(of(2, 9)[-1], "And 16 more, none of them shorter.")

    def test_the_legend_names_only_the_signs_that_are_there(self):
        def drawn(needs):
            parts = {**SHUTDOWN["parts"], "blind": {"name": "No signal", "needs": needs}}
            drawing = made(parts, SHUTDOWN["links"], shape="tree")
            return paint(drawing, compose(drawing), full_look(LOOK))

        self.assertIn(">2 of 3 causes are enough<", drawn(2))
        self.assertEqual(drawn(2).count(">2/3<"), 2)
        self.assertNotIn("of 3 causes", drawn("any"))
        self.assertIn(">all causes together<", drawn("any"))


class Commands(unittest.TestCase):
    def ask(self, *words, data=None):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "d.json")
            path.write_text(json.dumps(data or {"title": "T", **SHUTDOWN}), "utf-8")
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(out):
                code = sketchif.main([words[0], str(path), *words[1:]])
        return code, out.getvalue().splitlines()

    def test_the_smallest_groups(self):
        code, lines = self.ask("causes", "top")
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[-1], "2: Valve 1 stays open + Valve 2 stays open")
        self.assertEqual(self.ask("causes")[1], lines)
        self.assertEqual(len(self.ask("causes", "blind")[1]), 4)

    def test_a_part_that_has_no_causes(self):
        self.assertEqual(self.ask("causes", "logic")[0], 1)
        self.assertEqual(self.ask("causes", "nobody")[0], 1)
        self.assertEqual(self.ask("causes", data={"parts": {"a": "A"}})[0], 1)

    def test_what_happens_at_the_top(self):
        for off, line in (
            (("pt1",), "Pressure gets too high: it doesn't happen"),
            (("pt1", "pt3"), "Pressure gets too high: it happens (No signal)"),
            (("logic",), "Pressure gets too high: it happens"),
        ):
            self.assertEqual(self.ask("without", *off), (0, [line]))

    def test_a_tree_in_a_smaller_drawing(self):
        data = {
            "parts": {"plant": {"name": "Plant", "inside": "off"}},
            "inner": {"off": {key: SHUTDOWN[key] for key in ("parts", "links")}},
        }
        self.assertEqual(
            self.ask("without", "plant/logic", data=data)[1],
            ["Inside Plant, Pressure gets too high: it happens"],
        )
        self.assertEqual(len(self.ask("causes", "plant/top", data=data)[1]), 6)

    def test_what_the_other_commands_do_with_it(self):
        change = '{"parts": {"blind": {"needs": "any"}}}'
        code, lines = self.ask("change", change, "--dry")
        self.assertEqual((code, lines), (0, ["parts: changed blind"]))
        self.assertIn('"needs":2', self.ask("show", "blind")[1][0])


class Everywhere(unittest.TestCase):
    def test_the_examples_of_the_guide_are_right(self):
        text = (ROOT / "skills/sketchif/references/trees.md").read_text("utf-8")
        whole = [json.loads(one) for one in re.findall(r"```json\n(\{.*?)```", text, re.S)]
        self.assertEqual(len(whole), 2)
        for data in whole:
            self.assertEqual(wrong(build(data)), [])

    def test_the_other_formats_take_all_of_it(self):
        owned = {"parts": {"a": "Ada", "b": "Shop"}, "links": {"a > b": {"share": "40 %"}}}
        for data in (REVIEW, SHUTDOWN, owned):
            for shape in ("tree", "wide", "tall"):
                drawing = made(**data, shape=shape)
                sheet, look = compose(drawing), full_look(LOOK)
                self.assertEqual(problems(drawing, sheet), [])
                to_drawio(drawing, sheet, look)
                to_mermaid(drawing, look)
                self.assertIn('data-part="', to_page(drawing, sheet))
                redline(*_changed(drawing), look)


def _changed(drawing):
    """The same drawing with one part more, as `compare` wants it."""
    data = json.loads(json.dumps(drawing.source))
    data["parts"]["new"] = "Something new"
    found = compare(drawing, build(data))
    return found, *together(found)


class Shares(unittest.TestCase):
    PARTS = {"a": "Ada", "b": "Ben", "c": "Shop"}

    def test_more_than_everything_is_wrong(self):
        drawing = made(self.PARTS, {"a > c": {"share": "60 %"}, "b > c": {"share": 45}})
        self.assertEqual(wrong(drawing), ["The shares of Shop add up to 105 %."])
        self.assertEqual(drawing.links["a > c"].words, "60 %")

    def test_half_goes_up_and_the_whole_number_is_looked_up(self):
        drawing = made(self.PARTS, {"a > c": {"share": ["6.25 %", "register"]}})
        self.assertEqual(drawing.links["a > c"].words, "6.3 %")
        [fact] = share_facts(drawing.links["a > c"].more["share"])
        self.assertEqual(fact.value, "6.25 %")

    def test_the_rest_is_not_known(self):
        drawing = made(self.PARTS, {"a > c": {"share": ["60 %", "register"]}, "b > c": "sells"})
        self.assertEqual(wrong(drawing), [])
        self.assertIn("Shop: 40 % not known.", said(drawing))

    def test_rounded_shares_are_whole(self):
        links = {f"{one} > c": {"share": "33.3 %"} for one in "abd"}
        drawing = made({**self.PARTS, "d": "Dora"}, links)
        self.assertNotIn("% not known", said(drawing))


if __name__ == "__main__":
    unittest.main()
