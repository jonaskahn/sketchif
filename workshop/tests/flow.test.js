// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
global.Rules = require("../../skills/sketchif/assets/rules.js");
global.Views = require("../../skills/sketchif/assets/views.js");
global.Shapes = require("../../skills/sketchif/assets/shapes.js");
global.Runs = require("../../skills/sketchif/assets/runs.js");
const Flow = require("../../skills/sketchif/assets/flow.js"), { choices: CHOICES } = Rules;

const SCRIPTS = path.join(__dirname, "../../skills/sketchif/scripts");
const python = (code, value) => JSON.parse(execFileSync("python3", ["-c", `import json,sys\nsys.path.insert(0, sys.argv[1])\nvalue = json.loads(sys.stdin.read())\n${code}`, SCRIPTS], { encoding: "utf8", input: JSON.stringify(value), maxBuffer: 1e8 }));

test("the page and the script draw the same steps and arrows, letter by letter", () => {
  const cases = CHOICES.edge.flatMap((edge) => [[0, 0, 0, 0.6], [3, 1, 10, 1], [12, 1.5, 24, 1.2], [28, 4, 6, 1]].map(([corner, line, bend, head]) => ({ edge, corner, line, bend, head })));
  const ways = [[[0, 0], [90, 0]], [[250, 40], [271, 40], [271, 300]], [[40, 80], [40, 60], [30, 60], [30, 9]], [[500, 10], [420, 10], [420, 90], [380, 90]]];
  const box = { x: 170, y: 22, w: 156, h: 78 }, ink = { box: "[box]", rim: "[rim]", line: "[line]" };
  const theirs = python(`
from engine.place import Box
from engine.signs import arrow_ways, task
print(json.dumps([[task(Box(**value["box"]), look, value["ink"]), *[arrow_ways([tuple(p) for p in way], look, main) for way in value["ways"] for main in (True, False)]] for look in value["cases"]]))`, { cases, ways, box, ink });
  cases.forEach((look, n) => assert.deepEqual([Flow.task(box, look, ink), ...ways.flatMap((way) => [true, false].map((main) => Flow.arrow(way, look, main)))], theirs[n], JSON.stringify(look)));
});

/** A net with a question after "x", a way to "y" for run a, and a loop over "n" for run b. */
const NET = {
  steps: { x: { a: [0], b: [0, 2] }, y: { a: [1] }, z: { a: [2] }, n: { b: [1] } },
  arrows: [["start", "x", "a b"], ["x", "ask", "a b"], ["ask", "y", "a"], ["y", "z", "a"], ["z", "end", "a"], ["ask", "n", "b"], ["n", "x", "b"]].map(([from, to, runs], n) => ({ n: `${n}`, from, to, runs: runs.split(" ") })),
};
const { runs } = Runs.open({ parts: { p: "P", q: "Q" }, links: { "p > q": "x" }, runs: {
  a: { steps: [{ on: "p", say: "x" }, { on: "p > q", say: "y", without: { q: "stop: nobody" } }, { on: "p", say: "z" }] },
  b: { steps: [{ on: "p", say: "x" }, { on: "q", say: "n", without: { q: "go on: later" } }, { on: "p", say: "x" }] },
} });
const reach = (id, off = []) => Flow.reach(NET, runs.get(id), Runs.walk(runs.get(id), new Set(off)));

test("a run uses its own way, up to its end", () => {
  const { nodes, arrows, stop } = reach("a");
  assert.deepEqual([[...nodes].sort(), [...arrows].sort(), stop], [["ask", "end", "start", "x", "y", "z"], ["0", "1", "2", "3", "4"], null]);
  assert.deepEqual([...reach("b").arrows].sort(), ["0", "1", "5", "6"]);
});

test("a run that stops goes no further than its step, as the script says", () => {
  const { nodes, arrows, stop } = reach("a", ["q"]);
  assert.deepEqual([[...nodes].sort(), [...arrows].sort(), stop], [["ask", "start", "x", "y"], ["0", "1", "2"], "y"]);
  assert.equal(reach("b", ["q"]).stop, null, "It goes on without the part.");
});

test("a symbol knows its steps in every run", () => {
  assert.deepEqual(Flow.stepsOf({ dataset: { at: "paid:3 back:3,7" } }), { paid: [3], back: [3, 7] });
});
