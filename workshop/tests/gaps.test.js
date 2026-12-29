// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// People take a box out of a tree, and the numbers, the answers or the causes are open. The page says it when the script does.
"use strict";

const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const { ROOT, load, python } = require("./code.js");

load("en");
const example = (name) => JSON.parse(fs.readFileSync(path.join(ROOT, "examples", `${name}.json`), "utf8"));
const TREES = ["pen-trial", "travel-approval"], copy = (data) => JSON.parse(JSON.stringify(data));

test("the page says what is open in a tree when the script refuses it", () => {
  const all = [];
  for (const name of TREES) {
    const whole = example(name);
    for (const first of [whole, ...Object.values(whole.inner || {})].filter((one) => one.shape === "tree")) {
      const { inside: _, ...data } = copy(first);
      for (const part of Object.values(data.parts)) if (part.inside) delete part.inside;
      const ids = Object.keys(data.parts), keys = Object.keys(data.links);
      all.push(data);
      for (const id of ids) all.push(Acts.run("remove", data, [], { parts: [id], groups: [], links: [] }).data);
      for (const key of keys) all.push(Acts.run("remove", data, [], { parts: [], groups: [], links: [key] }).data);
      for (const id of ids) all.push({ ...data, parts: { ...data.parts, [id]: { ...Change.copy(data).parts[id], is: "question" } } });
      for (const id of ids) for (const needs of ["all", 2]) all.push({ ...data, parts: { ...data.parts, [id]: { ...data.parts[id], needs } } });
    }
  }
  const said = python(`
from engine.model import plain
from engine import causes, counts, questions
out = []
for one in json.load(sys.stdin):
    drawing = plain(one)
    out.append([bool(kind.problems(drawing)) for kind in (counts, questions, causes)])
print(json.dumps(out))`, { input: JSON.stringify(all) });
  const mine = all.map((data) => { const keys = Gaps.find(Model.open(data)).map((one) => one.key); return ["numbers", "answers", "causes"].map((key) => keys.includes(`edit_gap_${key}`)); });
  assert.deepEqual(mine, said);
  assert.ok([0, 1, 2].every((n) => said.some((one) => one[n])), "each of the three is there");
});
