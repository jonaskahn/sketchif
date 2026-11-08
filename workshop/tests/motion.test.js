// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const path = require("node:path");

const load = (name) => require(path.join(__dirname, "../../skills/sketchif/assets", `${name}.js`));
global.Rules = load("rules");
const Motion = load("motion"), Runs = load("runs");

/** Three boxes in a row, 100 wide and 60 high, with an arrow between neighbours. */
const at = { a: 0, b: 200, c: 400 };
const edge = (id) => {
  const x = at[id], out = [];
  for (let i = 0; i < 100; i += 4) out.push({ x: x + i, y: 0 });
  for (let i = 0; i < 60; i += 4) out.push({ x: x + 100, y: i });
  for (let i = 100; i > 0; i -= 4) out.push({ x: x + i, y: 60 });
  for (let i = 60; i > 0; i -= 4) out.push({ x, y: i });
  return Motion.line(out);
};
const see = {
  share: () => 1,
  road(leg) {
    const [from, to] = leg.back ? [leg.to, leg.from] : [leg.from, leg.to], side = [{ x: at[from] + 100, y: 30 }, { x: at[to], y: 30 }];
    return Motion.line(leg.back ? side.reverse() : side);
  },
  glide: (leg, now) => Motion.line([now, Motion.near(edge(leg.to), now)]),
  join: (id, from, to) => Motion.around(edge(id), from, to),
  home: (id) => edge(id).points[0],
};
const drawing = Runs.open({
  parts: { a: "A", b: "B", c: "C" }, links: { "a > b": { answer: "yes" }, "b > c": { answer: "yes" } },
  runs: {
    line: { steps: [{ on: "a > b", say: "One." }, { on: "b > c", say: "Two." }, { on: "a < b", say: "Three." }] },
    split: { steps: [{ on: "a > b", say: "One." }, { together: [{ on: "b > c", say: "Two." }, { on: "b", say: "Two." }] }, { on: "a < b", say: "Three." }] },
  },
});

for (const id of ["line", "split"]) {
  test(`no point jumps or cuts through a box: ${id}`, () => {
    const run = drawing.runs.get(id), plan = Motion.plan(Runs.journey(run, drawing.links, Runs.walk(run, new Set())), see), old = new Map();
    for (const { tracks } of plan) {
      for (let k = 0; k <= 240; k += 1) {
        const dots = tracks.map((track) => Motion.spot(track, k / 60, 4)).filter(Boolean);
        assert.ok(dots.length, "somebody is always there");
        for (const dot of dots) {
          const { x, y } = dot.at, before = old.get(dot.id);
          if (before) assert.ok(Math.hypot(x - before.x, y - before.y) < 25, `${id}: ${dot.id} jumps`);
          for (const left of Object.values(at)) assert.ok(!(x > left + 3 && x < left + 97 && y > 3 && y < 57), `${id}: inside a box at ${x} ${y}`);
          old.set(dot.id, dot.at);
        }
      }
    }
  });
}

test("the point takes the shorter way along the edge", () => {
  const way = Motion.around(edge("a"), { x: 0, y: 30 }, { x: 40, y: 0 });
  assert.ok(Math.abs(way.long - 70) < 3, String(way.long));
});
