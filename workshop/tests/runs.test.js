// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
global.Rules = require("../../skills/sketchif/assets/rules.js");
global.say = require("../../skills/sketchif/assets/words.js");
const Runs = require("../../skills/sketchif/assets/runs.js");

const ROOT = path.join(__dirname, "..", "..");
const shop = JSON.parse(fs.readFileSync(path.join(ROOT, "workshop/tests/small/shop.json"), "utf8"));

for (const name of ["shop", "search"]) test(`the page and the script agree on what happens when a part is off: ${name}`, () => {
  const { runs, parts } = Runs.open(JSON.parse(fs.readFileSync(path.join(ROOT, `workshop/tests/small/${name}.json`), "utf8")));
  for (const id of parts.keys()) {
    const said = execFileSync("python3", [path.join(ROOT, "skills/sketchif/scripts/sketchif.py"), "without", path.join(ROOT, `workshop/tests/small/${name}.json`), id], { encoding: "utf8" });
    for (const run of runs.values()) {
      const line = said.split("\n").find((one) => one.startsWith(`${run.name}: `));
      assert.ok(line.startsWith(`${run.name}: ${Runs.walk(run, new Set([id])).result}`), `${id}: ${line}`);
    }
  }
});

test("a speed changes every step, but people can always read it, and fixed steps stay", () => {
  const steps = [{ say: "One two three four five six seven eight nine." }, { say: "Go." }, { say: "Go.", seconds: 5 }], base = [6, 3, 5];
  assert.deepEqual(Runs.hurry(base, steps, "medium"), base);
  assert.deepEqual(Runs.hurry(base, steps, "slow"), [10, 5, 5]);
  assert.deepEqual(Runs.hurry(base, steps, "fast"), [4, 2, 5]);
  const [long, short] = Runs.hurry([4, 1.2], steps, "faster");
  assert.equal(long, 0.5 + 9 / 4.5); assert.equal(short, 1);
  const [quick, least] = Runs.hurry([4, 1.2], steps, "fastest");
  assert.ok(quick < long && least < short && least > 0.6);
});

test("a total is shared, and fixed steps keep their time", () => {
  const { steps } = Runs.open(shop).runs.get("order");
  const seconds = Runs.share(steps, 18);
  assert.ok(Math.abs(seconds.reduce((a, b) => a + b, 0) - 18) < 1e-9);
  assert.equal(seconds[1], 5);
  assert.ok(seconds[0] > seconds[3], "60 ms stays longer than 5 ms");
});

test("a total that is too short never makes a step unreadable", () => {
  const { steps } = Runs.open(shop).runs.get("order");
  assert.ok(Math.min(...Runs.share(steps, 3)) >= 2);
});

test("without a total, longer sentences get more time", () => {
  const steps = [{ say: "Short one." }, { say: "This sentence has many more words, so it needs more time to read." }];
  const [short, long] = Runs.share(steps);
  assert.ok(long > short && short >= 2);
});

test("times are read and written", () => {
  for (const text of ["40 ms", "1.5 s", "3 min", "2 h", "2 days", "1 week", "11 months", "2 years"]) assert.equal(Runs.sayTime(Runs.timeOf(text)), text);
  assert.equal(Runs.timeOf(undefined), null);
});

test("a chain follows the arrows one way", () => {
  const { links } = Runs.open(shop);
  assert.deepEqual([...Runs.chain(links, "queue", "out")].sort(), ["mail", "queue"]);
  assert.deepEqual([...Runs.chain(links, "db", "in")].sort(), ["api", "app", "db", "support"]);
});

test("the moving point goes in and brings the answer back", () => {
  const { links, runs } = Runs.open(shop), run = runs.get("order");
  const trip = Runs.journey(run, links, Runs.walk(run, new Set()));
  const ways = trip.map((tracks) => tracks.flatMap((track) => track.legs).map((leg) => `${leg.from}${leg.back ? " <" : " >"} ${leg.to}`));
  assert.deepEqual(ways, [["app > api"], ["api > pay", "pay < api"], ["api > db", "db < api"], ["api > queue"], ["api < app"]]);
  assert.deepEqual(trip[3].map((track) => track.end), [undefined, "in"], "nobody waits for the queue, so its message is a point of its own");
});

test("nothing moves in a step that is left out, or after the run stops", () => {
  const { links, runs } = Runs.open(shop), run = runs.get("order");
  const legs = (off) => Runs.journey(run, links, Runs.walk(run, new Set(off))).map((tracks) => tracks.flatMap((track) => track.legs));
  assert.deepEqual(legs(["queue"])[3], []);
  assert.deepEqual(legs(["pay"]).slice(1).flat(), []);
});

/* ---------- several points ---------- */

const step = (on, say = "One thing.", more = {}) => ({ on, say, ...more });
const search = (more = {}) => Runs.open({
  parts: { app: "App", node: "Node", a: "A", b: "B", out: "Out" },
  links: { "app > node": { name: "ask", answer: "list" }, "node > a": { answer: "ids" }, "node > b": { answer: "ids" }, "a > out": "", "b > out": "", "out > app": "" },
  runs: more,
});
const paths = (drawing, id, { off = [], single = false } = {}) => {
  const run = drawing.runs.get(id), walked = Runs.walk(run, new Set(off));
  return Runs.journey(run, drawing.links, walked, Runs.moments(run, single)).map((tracks) => tracks.map((track) =>
    [`${track.id}${track.out ? `<${track.out}` : ""}`, ...track.legs.map((leg) => `${leg.kind} ${leg.from} ${leg.to}`), track.end].filter(Boolean).join(", ")));
};

test("one point becomes two, and they are one again before the next step", () => {
  const drawing = search({ r: { steps: [step("app > node"), { together: [step("node > a"), step("node > b")] }, step("app < node")] } });
  assert.deepEqual(drawing.runs.get("r").steps.map((one) => one.number), ["1", "2a", "2b", "3"]);
  assert.deepEqual(paths(drawing, "r"), [
    ["1, go app node"],
    ["1, go node b, go b node", "2<1, go node a, go a node"],
    ["1, join", "2, go node app"],
  ]);
  assert.deepEqual(paths(drawing, "r", { single: true })[1], ["1", "2<1, go node a, go a node"], "one by one: the other one waits");
});

test("a run can begin with several points", () => {
  const drawing = search({ r: { steps: [{ together: [step("a > out"), step("b > out")] }, step("out > app")] } });
  assert.deepEqual(paths(drawing, "r"), [["1, go a out", "2, go b out"], ["1, go out app", "2, join"]]);
});

test("ways in turn: the first point waits where the others come too", () => {
  const drawing = search({ r: { steps: [step("app > node"), { "in turn": [step("node > a"), step("node > b")] }, step("app < node")] } });
  assert.equal(Runs.moments(drawing.runs.get("r")).length, 4);
  assert.deepEqual(paths(drawing, "r")[2], ["1, go node b, go b node", "2"]);
});

test("when the first one is enough, the slow one stops where it is", () => {
  const race = { together: [[step("node > a", "Slow.", { takes: "4 s" }), step("a > out", "Never.", { takes: "1 ms" })], [step("node > b", "Fast.", { takes: "1 s" }), step("b > out", "There.", { takes: "1 ms" })]], wait: "first" };
  const drawing = search({ r: { steps: [step("app > node", "Go.", { takes: "1 ms" }), race, step("out > app", "Done.", { takes: "1 ms" })] } }), run = drawing.runs.get("r");
  assert.deepEqual([...Runs.walk(run, new Set()).late], [3]);
  assert.equal(Runs.clock(run).total, 1003);
  assert.deepEqual(paths(drawing, "r")[3], ["1, go out app", "2, fade"]);
  assert.equal(Runs.walk(run, new Set(["b"])).result, "works differently", "the slow one is enough");
  assert.equal(Runs.walk(run, new Set(["a", "b"])).result, "not known");
});

test("ways that go together count once in real time", () => {
  const takes = (takes) => ({ takes }), drawing = search({ r: { steps: [step("app > node", "Go.", takes("2 ms")), { together: [step("node > a", "A.", takes("10 ms")), step("node > b", "B.", takes("30 ms"))] }, step("app < node", "Back.", takes("1 ms"))] } });
  assert.deepEqual(Runs.clock(drawing.runs.get("r")).map((end) => end.ms), [2, 12, 32, 33]);
});

test("a point without an arrow to follow walks back, and never jumps", () => {
  const drawing = search({ r: { steps: [step("a > out"), step("b > out")] } });
  assert.deepEqual(paths(drawing, "r")[1], ["1, walk out b, go b out"]);
});
