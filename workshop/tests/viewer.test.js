// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const viewer = require("../../skills/sketchif/assets/viewer.js");

const ROOT = path.join(__dirname, "..", "..");
const shop = JSON.parse(fs.readFileSync(path.join(ROOT, "examples/shop.json"), "utf8"));

test("the page and the script agree on what happens when a part is off", () => {
  const { runs, parts } = viewer.open(shop);
  for (const id of parts.keys()) {
    const said = execFileSync("python3", [path.join(ROOT, "skills/sketchif/scripts/sketchif.py"), "without", path.join(ROOT, "examples/shop.json"), id], { encoding: "utf8" });
    for (const run of runs.values()) {
      const line = said.split("\n").find((one) => one.startsWith(`${run.name}: `));
      assert.ok(line.startsWith(`${run.name}: ${viewer.walk(run, new Set([id])).result}`), `${id}: ${line}`);
    }
  }
});

test("a total is shared, and fixed steps keep their time", () => {
  const { steps } = viewer.open(shop).runs.get("order");
  const seconds = viewer.share(steps, 18);
  assert.ok(Math.abs(seconds.reduce((a, b) => a + b, 0) - 18) < 1e-9);
  assert.equal(seconds[1], 5);
  assert.ok(seconds[0] > seconds[3], "60 ms stays longer than 5 ms");
});

test("a total that is too short never makes a step unreadable", () => {
  const { steps } = viewer.open(shop).runs.get("order");
  assert.ok(Math.min(...viewer.share(steps, 3)) >= 2);
});

test("without a total, longer sentences get more time", () => {
  const steps = [{ say: "Short one." }, { say: "This sentence has many more words, so it needs more time to read." }];
  const [short, long] = viewer.share(steps);
  assert.ok(long > short && short >= 2);
});

test("times are read and written", () => {
  for (const text of ["40 ms", "1.5 s", "3 min", "2 h", "2 days", "1 week"]) assert.equal(viewer.sayTime(viewer.timeOf(text)), text);
  assert.equal(viewer.timeOf(undefined), null);
});

test("a chain follows the arrows one way", () => {
  const { links } = viewer.open(shop);
  assert.deepEqual([...viewer.chain(links, "queue", "out")].sort(), ["mail", "queue"]);
  assert.deepEqual([...viewer.chain(links, "db", "in")].sort(), ["api", "app", "db", "support"]);
});

test("the moving point goes in and brings the answer back", () => {
  const { links, runs } = viewer.open(shop), run = runs.get("order");
  const trip = viewer.journey(run, links, viewer.walk(run, new Set()));
  const ways = trip.map((legs) => legs.map((leg) => `${leg.from}${leg.back ? " <" : " >"} ${leg.to}`));
  assert.deepEqual(ways, [["app > api"], ["api > pay", "pay < api"], ["api > db", "db < api"], ["api > queue"], ["api < app"]]);
  assert.equal(trip[3][0].gone, true, "nobody waits for the queue");
});

test("nothing moves in a step that is left out, or after the run stops", () => {
  const { links, runs } = viewer.open(shop), run = runs.get("order");
  assert.deepEqual(viewer.journey(run, links, viewer.walk(run, new Set(["queue"])))[3], []);
  assert.deepEqual(viewer.journey(run, links, viewer.walk(run, new Set(["pay"]))).slice(1).flat(), []);
});
