// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const ROOT = path.join(__dirname, "..", ".."), ASSETS = path.join(ROOT, "skills/sketchif/assets");
const load = (name) => require(path.join(ASSETS, `${name}.js`));
global.Rules = load("rules");
global.say = load("words");
global.Shapes = load("shapes");
global.Views = load("views");
const Plan = load("plan");
const [first, last] = (process.env.SYSTEMS || "0:16").split(":").map(Number);

/** What the script says about our plan of two years, and about made-up ones. */
const python = (code) => JSON.parse(execFileSync("python3", ["-c", `
import json, sys
sys.path[:0] = [${JSON.stringify(path.join(ROOT, "skills/sketchif/scripts"))}, ${JSON.stringify(path.join(ROOT, "workshop"))}]
sys.dont_write_bytecode = True
${code}`], { encoding: "utf8", maxBuffer: 1 << 28 }));
const DRAWINGS = `
from engine.look import full_look
from engine.model import build
from engine.paint_plan import _words, chart
from engine.plan import chain, late_words, placed, room
from tests.support import LOOK, drawing
from tests.test_plan import random_plan, with_rows
LATE = ((1, "month"), (3, "week"), (11, "day"), (13, "month"))
looks = [LOOK, *({**LOOK, **more} for more in (
    {"shape": "cut", "side": "none", "corner": 10, "ground": "line", "bend": 0},
    {"shape": "scoop", "side": "none", "corner": 3, "ground": "dash", "bend": 24},
    {"corner": 0, "ground": "none", "line": 1}))]
all_ = [build(drawing("library"))] + [with_rows(random_plan(n)) for n in range(${first}, ${last})]
all_ += [with_rows({"a": {"name": "Permit", "from": "2027-05-03", "takes": "5 months"},
    "b": {"name": "Paint", "after": ["a"]}, "c": {"name": "Contract ends", "on": "2028-06-30"}})]
`;

test("a month after the 31st, leap years and exact days", () => {
  const said = python(`
from datetime import date
from engine.plan import later
days = ("2027-01-31", "2028-01-31", "2028-02-29", "2027-10-31", "2027-12-31", "2099-12-30", "1999-02-28")
print(json.dumps([[d, t, str(later(date.fromisoformat(d), t))] for d in days for u in ("day", "week", "month", "year") for t in ((n, u) for n in (0, 1, 2, 11, 12, 13, 25))]))`);
  assert.ok(said.length > 150);
  for (const [day, takes, want] of said) assert.equal(Plan.later(Plan.dayFrom(day), takes), Plan.dayFrom(want), `${day} ${takes}`);
});

test("the page and the script say the same about a task that is late", () => {
  const said = python(`${DRAWINGS}
out = []
for full in all_:
    for id_, plan in full.more["plans"].items():
        rows, pairs = chain(plan)
        known = [r for r, place in placed(plan).items() if not place.open]
        out.append({"raw": full.source["plans"][id_], "id": id_, "order": list(plan.rows), "chain": sorted(rows),
            "pairs": sorted(" > ".join(p) for p in pairs), "rows": {r: [room(plan, r), [late_words(plan, r, t) for t in LATE]] for r in known}})
print(json.dumps([LATE, out]))`);
  const [LATE, plans] = said;
  let seen = 0;
  for (const { raw, id, order, chain, pairs, rows } of plans) {
    const plan = Plan.read(raw, order, id), own = Plan.chain(plan);
    assert.deepEqual([...own.rows].sort(), chain);
    assert.deepEqual([...own.pairs].sort(), pairs);
    for (const [row, [room, lines]] of Object.entries(rows)) {
      assert.equal(Plan.room(plan, row), room, row);
      LATE.forEach((takes, n) => assert.deepEqual(Plan.lateWords(plan, row, takes), lines[n]));
      seen += 1;
    }
  }
  assert.ok(seen > 12);
});

test("the page draws every plan as the script does, letter by letter, also in other looks and when a task is late", () => {
  const said = python(`${DRAWINGS}
out = []
for n, full in enumerate(all_):
    look = full_look(looks[n % 4])
    ink = {name: f"var(--{name})" for name in look["day"]}
    for id_, plan in full.more["plans"].items():
        words = _words(full, plan, True)
        for late in (None, *((r, LATE[i % 4]) for i, r in enumerate(placed(plan)) if i % 3 == n % 3)):
            svg, wide, high = chart(plan, words, look, ink, late)
            out.append({"raw": full.source["plans"][id_], "id": id_, "words": words, "look": look, "ink": ink, "late": late, "svg": svg, "wide": wide, "high": high})
print(json.dumps(out))`);
  assert.ok(said.length > 20);
  for (const { raw, id, words, look, ink, late, svg, wide, high } of said) {
    const own = Plan.chart(Plan.read(raw, words.order, id), words, look, ink, late);
    if (own.svg !== svg) assert.deepEqual(own.svg.split("<").filter((one, n) => one !== svg.split("<")[n]).slice(0, 2), svg.split("<").filter((one, n) => one !== own.svg.split("<")[n]).slice(0, 2));
    assert.deepEqual([own.wide, own.high], [wide, high]);
  }
});
