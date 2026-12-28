// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const SKILL = path.join(__dirname, "../../skills/sketchif"), load = (name) => require(path.join(SKILL, "assets", `${name}.js`));
global.Rules = load("rules");
const Rider = global.Rider = load("rider"), Keep = load("keep"), Paste = load("paste");
const python = (code, value) => JSON.parse(execFileSync("python3", ["-c", `import json,sys\nsys.path.insert(0, sys.argv[1])\nvalue = json.loads(sys.argv[2])\n${code}`, path.join(SKILL, "scripts"), JSON.stringify(value)], { encoding: "utf8" }));

const DOT = "M4 12a8 8 0 1 0 16 0a8 8 0 1 0 -16 0z", NOZZLE = "M6 3h12v7l-6 9-6-9z", BOAT = "M4 5h13l4 7-4 7h-13z";
const EVERY = "m4 4 8-2q4 0 4 4t-2 5s4 1 4 4-3 5-5 5a2 3 30 01-4-1.5V14H5l1e0-3zM9 8c1 0 2 1 2 2s-1 2-2 2z";
const near = (one, two, by = 0.02) => assert.ok(Math.abs(one - two) <= by, `${one} is not ${two}`);

test("the page and the script measure the same balance", () => {
  const shapes = [DOT, NOZZLE, BOAT, EVERY, "M2 12h20", "M3 3L21 21", "M0 0", "x"].flatMap((d) => [{ path: d, line: false }, { path: d, line: true }]);
  const theirs = python("from engine.rider import balance\nprint(json.dumps([balance(one['path'], one['line']) for one in value]))", shapes);
  shapes.forEach((shape, n) => { const { x, y, sides, over } = Rider.balance(shape); [x, y, sides, over].forEach((one, i) => near(one, theirs[n][i], 1e-9)); });
});

test("a shape that leans is found, and its middle comes onto the line", () => {
  const nozzle = Rider.balance({ path: NOZZLE });
  near(nozzle.x, 12); assert.ok(nozzle.y < 9.5 && nozzle.sides > 0.99 && nozzle.over < 0.85);
  assert.deepEqual(Rider.uneven({ path: NOZZLE }), ["a_stays", 80]);
  assert.equal(Rider.uneven({ path: DOT }), null);
  // A boat has a front. It may turn, but it can't go to all four sides without that.
  assert.equal(Rider.uneven({ path: BOAT, turn: true }), null);
  assert.equal(Rider.uneven({ path: "M4 12h14l-8-8z", turn: true })[0], "a_turns");
  assert.equal(Rider.uneven({ copy: "data:image/png;base64,AA==" }), null);
});

test("a path that is written again is the same shape", () => {
  const before = Rider.balance({ path: EVERY }), after = Rider.balance({ path: Rider.write(Rider.read(EVERY)) });
  for (const name of ["x", "y", "sides", "over"]) near(before[name], after[name]);
  const ahead = Rider.balance({ path: Paste.ahead("M12 2l6 18h-12z") });   // it looked up, and now it looks to the right
  assert.ok(ahead.over > 0.99 && ahead.x < 12);
});

test("the moves of a pasted picture are read, and unknown ones are left alone", () => {
  assert.deepEqual(Paste.matrix(""), [1, 0, 0, 1, 0, 0]);
  assert.deepEqual(Paste.matrix("translate(3 4) scale(2)"), [2, 0, 0, 2, 3, 4]);
  assert.deepEqual(Paste.matrix("rotate(90 12 12)").map((one) => Math.round(one)), [0, 1, -1, 0, 24, 0]);
  assert.equal(Paste.matrix("skewX(20)"), null);
});

test("a running icon that people choose goes with every look, and the ones before stay a choice", () => {
  const [a, b, own] = [DOT, NOZZLE, BOAT].map((d, n) => ({ name: `${n}`, path: d })), data = { look: { rider: a, riders: [b] }, looks: { night: { rider: b } } };
  Keep.ride(data, own);
  assert.deepEqual(data, { look: { rider: own, riders: [a, b] }, looks: { night: { rider: own } } });
  const turned = { ...own, path: DOT.replace("4 12", "5 12") };
  Keep.ride(data, turned, [], own);
  assert.deepEqual(data.look, { rider: turned, riders: [a, b] }, "the same icon in another position takes the place of the first one");
});

test("each running icon can be chosen once", () => {
  const [a, b, c] = [DOT, NOZZLE, BOAT].map((d, n) => ({ name: `${n}`, path: d }));
  assert.deepEqual(Keep.choices({ rider: a, riders: [b] }, { rider: { path: DOT } }, undefined, { riders: [b, c] }), [a, b, c]);
});

test("no file of the page can end its script too early", () => {
  for (const name of fs.readdirSync(path.join(SKILL, "assets"))) assert.ok(!/<\/script/i.test(fs.readFileSync(path.join(SKILL, "assets", name), "utf8")), name);
});
