# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""One process from several runs. Where the runs are the same there is one path, and where they part
there is a question.

A run itself never splits on a decision, so "what if this stops?" stays simple for each of them.
This module only lays them on top of each other. `flow_place.py` finds the places, and `signs.py`
draws the symbols of BPMN 2.0.2.
"""

import re
from dataclasses import dataclass, field

from .model import plain_id
from .runs import touches
from .words import say

MOST_RUNS, MOST_WAYS = 8, 5
ASK_KEY = re.compile(r"^(\S+?)(?: #(\d+))?$")
START, END, STEP, ASK, ALL, MEET = "start", "end", "step", "ask", "all", "meet"


@dataclass
class Ask:
    """The question where runs part, and a short name for the way of each run."""

    question: str
    ways: dict[str, str] = field(default_factory=dict)


@dataclass
class Process:
    """Some runs of one drawing that are one process. The first run is the main one. `sheet` keeps
    the finished places, so that the check and the picture have the same ones."""

    id: str
    name: str
    runs: list[str]
    asks: dict[str, Ask] = field(default_factory=dict)
    strange: list[str] = field(default_factory=list)  # the fields that nothing reads
    sheet: object = None


@dataclass
class Node:
    """One symbol. `part` does it or decides it, and `at` has the steps of the runs that it stands
    for: {run id: [index of a step]}. `store` is what the step reads or writes."""

    id: str
    kind: str
    part: str
    say: str = ""
    at: dict[str, list[int]] = field(default_factory=dict)
    main: bool = False
    store: str | None = None
    inside: bool = False


@dataclass
class Arrow:
    """The way from one symbol to the next. `runs` go here, and `name` says which way it is."""

    start: str
    end: str
    runs: list[str]
    main: bool = False
    name: str = ""


@dataclass
class Flow:
    """A process as symbols and arrows, in the order of its runs. `asked` are the used questions."""

    nodes: dict[str, Node]
    arrows: list[Arrow]
    asked: set[str]


def read_process(id_, entry, drawing, problems):
    """One entry of "processes"."""
    where, entry = f'Process "{id_}"', entry if isinstance(entry, dict) else {}
    plain_id("Process", id_, problems)
    runs = entry.get("runs")
    if not _is_list(runs):
        problems.append(f'{where} needs "runs": a list of run ids, the main one first.')
        runs = []
    if len(runs) > MOST_RUNS:
        problems.append(f"{where} has {len(runs)} runs, and {MOST_RUNS} is the most.")
    problems += [
        f'{where} has the run "{run}", but that run doesn\'t exist.'
        for run in runs
        if run not in drawing.runs
    ]
    problems += [f'{where}: the run id "{run}" may not have a space.' for run in runs if " " in run]
    asks = entry.get("asks") or {}
    if not isinstance(asks, dict):
        problems.append(f'{where}: "asks" must be an object with a question for each part.')
        asks = {}
    read = {key: _ask(key, one, runs, drawing, where, problems) for key, one in asks.items()}
    strange = [one for one in entry if one not in ("name", "runs", "asks")]
    return Process(id_, str(entry.get("name") or id_), list(runs), read, strange)


def _is_list(runs):
    """True for a list of names, each one once."""
    if not isinstance(runs, list) or not runs or not all(isinstance(run, str) for run in runs):
        return False
    return len(set(runs)) == len(runs)


def _ask(key, entry, runs, drawing, where, problems):
    found = ASK_KEY.match(key)
    if not found or found[1] not in drawing.parts:
        problems.append(f'{where} asks something at "{key}", but that part doesn\'t exist.')
    entry = {"say": entry} if isinstance(entry, str) else entry if isinstance(entry, dict) else {}
    ways = entry.get("ways") or {}
    if not entry.get("say") or not isinstance(ways, dict):
        problems.append(
            f'{where}, "{key}": write a question, or "say" with the question and "ways".'
        )
        ways = {}
    problems += [
        f'{where}, "{key}": "ways" has "{run}", but that is no run of this process.'
        for run in ways
        if run not in runs
    ]
    return Ask(str(entry.get("say") or ""), {run: str(word) for run, word in ways.items()})


def worker(step, drawing):
    """The part that does a step. A store only keeps things, so the other end does the work."""
    ends = touches(step, drawing)
    if len(ends) > 1 and _keeps(ends[0], drawing) and not _keeps(ends[1], drawing):
        return ends[1]
    return ends[0]


def _keeps(id_, drawing):
    return drawing.parts[id_].mark == "store"


def flow_of(process, drawing):
    """Lay the runs on top of each other."""
    web = _Web(process, drawing)
    for id_ in process.runs:
        web.follow(drawing.runs[id_])
    web.finish()
    return Flow(web.nodes, web.arrows, web.asked)


class _Web:
    """The symbols while the runs come in one by one. Two steps are the same one when they happen
    in the same place and say the same. A step of a way that goes at the same time as others is only
    the same as one of that very way, because there every way must come to its end."""

    def __init__(self, process, drawing):
        self.process, self.drawing = process, drawing
        self.nodes, self.ids, self.next = {}, {}, {}
        self.arrows, self.asked, self.open, self.forks = [], set(), [], set()

    def node(self, key, kind, part):
        """The symbol for this key. The first run that needs it makes it."""
        if key not in self.ids:
            self.ids[key] = f"{kind}{len(self.ids)}"
            self.nodes[self.ids[key]] = Node(self.ids[key], kind, part)
        return self.nodes[self.ids[key]]

    def join(self, before, after, run):
        for one in before:
            runs = self.next.setdefault(one.id, {}).setdefault(after.id, [])
            if run.id not in runs:
                runs.append(run.id)

    def follow(self, run):
        first = _key(run.steps[0]), run.steps[0].split is not None
        last, seen = [], []
        for chunk in _chunks(run):
            split = run.splits[chunk[0][1].split] if len(chunk) > 1 else None
            if not split or split.kind != "together":
                for index, step in chunk:
                    last = [self.step(run, index, step, (), last or [self.start(first, step)])]
                    seen.append(last[0].id)
                continue
            last = self.together(run, chunk, split, last or [self.start(first, chunk[0][1])])
            seen.append(last[0].id)
        self.open.append((run, last, len(last) == 1 and seen.count(last[0].id) > 1))

    def start(self, first, step):
        return self.node((START, first), START, worker(step, self.drawing))

    def step(self, run, index, step, home, before):
        """The symbol of one step, with an arrow from what was before."""
        part = worker(step, self.drawing)
        node = self.node((STEP, home, _key(step)), STEP, part)
        node.say = node.say or step.say
        ends = [id_ for id_ in touches(step, self.drawing) if id_ != part]
        node.store = next((id_ for id_ in ends if _keeps(id_, self.drawing)), None)
        holds = self.drawing.parts[step.part].inside if step.part else None
        node.inside |= bool(step.run or holds)
        node.at.setdefault(run.id, []).append(index)
        self.join(before, node, run)
        return node

    def together(self, run, chunk, split, before):
        """Ways at the same time: a (+) where they begin, and one where all of them are there. When
        the first one is enough there is no second (+), because it would be wrong, and the first one
        says it in words."""
        ways = {}
        for index, step in chunk:
            ways.setdefault(step.way, []).append((index, step))
        block = split.wait, tuple(_key(way[0][1]) for way in ways.values())
        fork = self.node((ALL, block), ALL, before[0].part)
        fork.say = say("draw_first") if split.wait == "first" else ""
        self.forks.add(fork.id)
        self.join(before, fork, run)
        ends = []
        for way in ways.values():
            last = [fork]
            for index, step in way:
                last = [self.step(run, index, step, (block, _key(way[0][1])), last)]
            ends += last
        meet = self.node((MEET, block), ALL if split.wait == "all" else MEET, ends[0].part)
        self.join(ends, meet, run)
        return [meet]

    def finish(self):
        """What only the whole process knows: the ends, the questions and the main way."""
        come_back = {run.id for run, _, again in self.open if again}
        for run, last, again in self.open:
            others = {id_ for runs in self.next.get(last[0].id, {}).values() for id_ in runs}
            # A run that ends with a step that it did before has come back. The others go on there.
            if not (again and others - come_back):
                self.join(last, self.node((END, last[0].id), END, last[0].part), run)
        for id_, after in list(self.next.items()):
            here = self.nodes[id_]
            if here.kind == MEET:
                self._meet(here, after)
            elif len(after) > 1 and id_ not in self.forks:
                ask = self.node((ASK, id_), ASK, here.part)
                self.next[id_] = {ask.id: sorted({r for runs in after.values() for r in runs})}
                self.next[ask.id] = after
        self._number()
        for kind, settle in ((ASK, self._ask), (ALL, self._home)):
            for node in self.nodes.values():
                if node.kind == kind:
                    settle(node)

    def _meet(self, here, after):
        """Where the first way is enough. Several steps after it: it's the place of the question.
        One step: the ways go straight there. Nothing: each way has an end of its own."""
        if len(after) > 1:
            here.kind = ASK
            return
        (goal, runs), *_ = after.items()
        for id_, found in list(self.next.items()):
            if here.id not in found:
                continue
            own = goal
            if self.nodes[goal].kind == END:
                own = self.node((END, id_), END, self.nodes[id_].part).id
            found[own] = [*found.pop(here.id), *found.get(own, ())]
        if self.nodes[goal].kind == END:
            del self.nodes[goal]
        del self.next[here.id], self.nodes[here.id]

    def _number(self):
        """The arrows. Those of the first run are the main way."""
        order = self.process.runs
        for id_, after in self.next.items():
            for goal, runs in after.items():
                runs = sorted(set(runs), key=order.index)
                self.arrows.append(Arrow(id_, goal, runs, order[0] in runs))
        main = {end for arrow in self.arrows if arrow.main for end in (arrow.start, arrow.end)}
        for node in self.nodes.values():
            node.main = node.id in main

    def _ask(self, node):
        """The question of a (X), who asks it, and the names of its ways."""
        ways = [arrow for arrow in self.arrows if arrow.start == node.id]
        before = [self.nodes[a.start] for a in self.arrows if a.end == node.id]
        steps = [step for one in before for step in self._steps(one)]
        doers = dict.fromkeys(self.nodes[arrow.end].part for arrow in ways)
        ends = [touches(step, self.drawing)[-1] for step in steps]
        homes = dict.fromkeys([*(doers if len(doers) == 1 else ()), *ends, node.part])
        homes = [id_ for id_ in homes if not _keeps(id_, self.drawing)] or [node.part]
        key = next((key for id_ in homes for key in self._keys(id_)), None)
        node.part = ASK_KEY.match(key)[1] if key else homes[0]
        ask = self.process.asks[key] if key else Ask("")
        self.asked |= {key} - {None}
        node.say = ask.question
        for arrow in ways:
            named = [ask.ways[run] for run in arrow.runs if run in ask.ways]
            arrow.name = named[0] if named else self.drawing.runs[arrow.runs[0]].name

    def _keys(self, id_):
        """The questions of a part that no other (X) has yet. A second one there is "id #2"."""
        return [
            key
            for key in self.process.asks
            if ASK_KEY.match(key)[1] == id_ and key not in self.asked
        ]

    def _steps(self, node):
        return [self.drawing.runs[r].steps[n] for r, at in node.at.items() for n in at]

    def _home(self, node):
        """A (+) stands where the next steps are done, when one part does all of them."""
        after = {self.nodes[a.end].part for a in self.arrows if a.start == node.id}
        if len(after) == 1:
            node.part = after.pop()


def _key(step):
    """What makes two steps the same one: the same place and the same words."""
    words = " ".join(step.say.lower().split()).rstrip(".。")
    return step.link or step.part, step.back, words


def _chunks(run):
    """The steps one by one, and all steps of a split together: [[(index, step), ...], ...]."""
    out, split = [], None
    for index, step in enumerate(run.steps):
        if step.split is not None and step.split == split:
            out[-1].append((index, step))
        else:
            out.append([(index, step)])
        split = step.split
    return out
