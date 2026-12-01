// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
global.Rules = require("../../skills/sketchif/assets/rules.js");
const say = require("../../skills/sketchif/assets/words.js");
const Causes = require("../../skills/sketchif/assets/causes.js");

const SCRIPTS = path.join(__dirname, "../../skills/sketchif/scripts"), WORKSHOP = path.join(__dirname, "..");
const python = (code, value) => JSON.parse(execFileSync("python3", ["-c", `import json,sys\nsys.path[:0] = sys.argv[1:3]\nvalue = json.loads(sys.stdin.read())\n${code}`, SCRIPTS, WORKSHOP], { encoding: "utf8", input: JSON.stringify(value), maxBuffer: 1e8 }));

test("the page and the script agree on what happens", () => {
  const [first, last] = (process.env.SYSTEMS || "0:60").split(":").map(Number);
  const cases = python(`import random
from engine.causes import NO, OPEN, YES, causes_of, follow, legend, tops
from engine.model import build
from tests.test_trees import random_causes
words, out = {YES: "yes", NO: "no", OPEN: "open"}, []
for seed in range(*value):
    data = random_causes(seed)
    drawing, pick = build(data), random.Random(seed)
    causes = list(causes_of(drawing))
    tries = [pick.sample(causes, pick.randint(0, len(causes))) for _ in range(12)]
    ends = [{id_: words[one] for id_, one in follow(drawing, set(off)).items()} for off in tries]
    out.append([data, tries, ends, tops(drawing), legend(drawing)])
print(json.dumps(out))`, [first, last]);
  for (const [source, tries, ends, tops, legend] of cases) {
    const tree = Causes.open(source);
    tries.forEach((off, n) => assert.deepEqual(Object.fromEntries(Causes.follow(tree, new Set(off))), ends[n], `${source.title}: ${off}`));
    assert.deepEqual(new Set(Causes.tops(tree)), new Set(tops));
    assert.deepEqual(Causes.signs(tree, say), legend);
  }
});

test("a drawing without causes has none", () => {
  const tree = Causes.open({ parts: { a: "A", b: { name: "B" } }, links: { "a > b": "asks" } });
  assert.equal(tree.causes.size, 0);
  assert.deepEqual([Causes.tops(tree), Causes.signs(tree, say), Causes.sign(tree, "b")], [[], [], null]);
});

test("a number is said as a fact, and a gap as a gap", () => {
  const source = {
    parts: { a: { name: "Read", count: [4524, "report.md"] }, b: "Left out", c: "Kept", d: { name: "All" } },
    links: { "a > b": { count: [4472, "report.md"], why: { "Not about it": 4000, "Too old": [] } }, "a > c": { count: [] }, "b > d": { count: 3 }, "c > d": { count: 1200 } },
  };
  assert.deepEqual(Causes.ofPart(source, "a", say), { "How many": ["4,524", "report.md", "4524"] });
  assert.deepEqual(Causes.ofPart(source, "b", say), { "How many": ["4,472", "report.md", "4472"], "Not about it": ["4,000", undefined, "4000"], "Too old": [] });
  assert.deepEqual(Causes.ofPart(source, "c", say), { "How many": [] });
  assert.deepEqual(Causes.ofPart(source, "d", say)["How many"][0], "1,203");
  assert.deepEqual(Causes.ofLink(source, "a > c", say), { "How many": [] });
});

test("what somebody owns through others", () => {
  const own = (links) => Causes.through({ parts: { ada: "Ada", hold: "Holding", shop: "Shop", mill: "Mill" }, links: Object.fromEntries(Object.entries(links).map(([key, share]) => [key, { share }])) }, "ada");
  assert.deepEqual(own({ "ada > hold": "50 %", "hold > shop": ["80 %", "register"], "hold > mill": 20, "ada > mill": "10 %" }), [{ id: "shop", share: 40 }, { id: "mill", share: 10 }]);
  assert.deepEqual(own({ "ada > hold": "50 %", "ada > mill": "50 %", "hold > shop": "60 %", "mill > shop": "40 %" }), [{ id: "shop", share: 50 }]);
  assert.deepEqual(own({ "ada > hold": "50 %", "hold > shop": [] }), []);
  assert.deepEqual(own({ "ada > hold": "50 %", "hold > shop": "50 %", "shop > hold": "50 %" }), []);
});
