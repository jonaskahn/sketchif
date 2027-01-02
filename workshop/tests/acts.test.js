// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const { load, python, systems: range } = require("./code.js");
const { start, digest, dice, level, ways, edit } = require("./people.js");

const [first, last] = range("0:20"), EDITS = Number(process.env.EDITS || 60);
load();
const systems = start(first, last);
const clashes = (data) => ways(data).flatMap((way) => { const one = level(data, way), drawing = Sheet.open(one), boxes = Sheet.boxes(drawing); assert.equal(boxes.size, drawing.parts.size, `a part without a place in ${way}`); return [...Sheet.clashes(drawing, boxes)].filter((clash) => clash.startsWith("on")).map((clash) => `${way} ${clash}`); });

test("after any edit the script takes the drawing, makes the same change, and one undo brings all back", () => {
  const all = [], done = new Map(), no = new Map(), said = new Set();
  systems.forEach((start, n) => {
    const roll = dice(first + n + 1), patches = [], digests = [], names = [];
    let data = start, clip = null;
    for (let i = 0; i < EDITS; i += 1) {
      const [name, way, picked, more] = edit(data, roll, clip), before = digest(data), where = `system ${first + n}, edit ${i}: ${name} ${JSON.stringify([way, picked, name === "paste" ? "" : more])}`;
      let out;
      try { out = Acts.run(name, data, way, picked, more); } catch (error) { error.message = `${where}\n${error.message}`; throw error; }
      assert.equal(digest(data), before, `${where}: the data before changed`);
      if (out.said) said.add(out.said.key);
      if (!out.patch) { no.set(name, (no.get(name) || 0) + 1); assert.equal(out.data, data); continue; }
      done.set(name, (done.get(name) || 0) + 1);
      assert.equal(digest(Change.apply(data, out.patch)), digest(out.data), where);
      assert.equal(digest(Change.apply(out.data, out.back)), before, `${where}: undo`);
      const was = clashes(data), fresh = clashes(out.data).filter((clash) => !was.includes(clash) && !["title", "look"].includes(name));
      assert.deepEqual(fresh, [], where);
      const shown = level(out.data, way);
      for (const table of ["parts", "groups", "links"]) for (const id of out.picked[table] || []) assert.ok(shown[table][id] !== undefined, `${where}: ${id} is picked and gone`);
      data = out.data; patches.push(out.patch); digests.push(digest(data)); names.push(where);
      if (i % 5 === 0) clip = Acts.clip(data, [], { parts: roll.some(Object.keys(data.parts), 3) });
    }
    all.push({ start, patches, digests, names });
  });
  const wrong = python(`
import hashlib
from engine.change import change
from engine.model import DrawingError, build
out = []
for one in json.load(sys.stdin):
    data = one["start"]
    for patch, wish, name in zip(one["patches"], one["digests"], one["names"]):
        data, _ = change(data, patch)
        text = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        try:
            build(json.loads(text))
        except DrawingError as error:
            out.append([name, str(error)])
            break
        if hashlib.sha256(text.encode()).hexdigest() != wish:
            out.append([name, "not the same data"])
            break
print(json.dumps(out))`, { input: JSON.stringify(all) });
  if (process.env.EDITS) console.log(Object.fromEntries(done), "\nnot:", Object.fromEntries(no), "\nsaid:", [...said].join(" "));
  assert.deepEqual(wrong.slice(0, 5), [], `${wrong.length} of ${all.length}`);
  assert.ok(Acts.NAMES.filter((name) => name !== "rename").every((name) => done.has(name)), `never done: ${Acts.NAMES.filter((name) => !done.has(name))}`);
});

const START = {
  format: 1, title: "A shop",
  parts: { a: "A", b: { name: "B", in: "own" }, c: { name: "C", in: "deep" }, d: { name: "D", in: "deep" }, e: { name: "E", inside: "box" }, f: { name: "F", inside: "box" } },
  groups: { own: "Own", deep: { name: "Deep", in: "own" } },
  links: { "a > b": "asks", "b > c": "", "c > d": "looks up", "b > e": { name: "sends", enters: "x" } },
  places: { a: [0, 0], b: [360, 0], c: [360, 240], d: [600, 240], e: [960, 0], f: [960, 240] },
  inner: { box: { parts: { x: "X", y: "Y" }, links: { "x > y": "" }, places: { x: [0, 0], y: [240, 0] }, sizes: 2, runs: { in: { name: "In", steps: [{ on: "x > y", say: "X tells Y" }] } } } },
  runs: { main: { name: "Main", steps: [
    { on: "a > b", say: "one", takes: "2 ms", without: { b: "stop: nothing works", c: "go on" } }, { on: "b > c", say: "two" }, { on: "c > d", say: "three" },
    { together: [[{ on: "c < d", say: "four a" }], [{ on: "e", say: "four b", run: "in" }]] }, { on: "a", say: "five" },
  ] } },
};
const act = (data, name, path, picked, more) => { const out = Acts.run(name, data, path, picked, more); assert.ok(out.patch, `${name}: ${JSON.stringify(out.said)}`); return out; };
const refuse = (data, name, path, picked, more) => { const out = Acts.run(name, data, path, picked, more); assert.ok(out.no && !out.patch, `${name} should not work`); return out.said.key; };
const own = (data, id) => data.parts[id]?.in, up = (data, id) => data.groups[id]?.in;

test("groups in groups: around, into, out, away and with a whole group at once", () => {
  let one = act(START, "group", [], { parts: ["c"] }, { name: "Small" }).data;
  assert.deepEqual([own(one, "c"), up(one, "small"), own(one, "d")], ["small", "deep", "deep"]);
  one = act(START, "group", [], { parts: ["c", "d"] }, { name: "Both" }).data;             // all of a group is the group
  assert.deepEqual([own(one, "c"), up(one, "deep"), up(one, "both")], ["deep", "both", "own"]);
  one = act(START, "group", [], { parts: ["b", "c"] }, { name: "Mix" }).data;
  assert.deepEqual([own(one, "b"), own(one, "c"), up(one, "mix"), own(one, "d")], ["mix", "mix", "own", "deep"]);
  one = act(START, "out", [], { groups: ["deep"] }); assert.equal(up(one.data, "deep"), undefined); assert.equal(one.said.key, "edit_alone");
  one = act(START, "out", [], { parts: ["c"] }).data; assert.equal(own(one, "c"), "own");
  one = act(START, "ungroup", [], { groups: ["own"] }); assert.deepEqual([one.data.groups.own, own(one.data, "b"), up(one.data, "deep"), own(one.data, "c")], [undefined, undefined, undefined, "deep"]);
  assert.deepEqual(one.picked.parts, ["b", "c", "d"]);
  one = act(START, "into", [], { parts: ["a"] }, { group: "deep" }).data; assert.equal(own(one, "a"), "deep");
  assert.equal(refuse(START, "into", [], { groups: ["own"] }, { group: "deep" }), "edit_itself");
  one = act(START, "into", [], { parts: ["b"] }, { group: "deep" }).data; assert.deepEqual([own(one, "b"), Boolean(one.groups.own)], ["deep", true]);
  one = act(START, "remove", [], { parts: ["c", "d"] }).data; assert.deepEqual(Object.keys(one.groups), ["own"]);
  one = act(START, "remove", [], { groups: ["own"] }).data; assert.deepEqual(Object.keys(one.groups), []);
  one = act(START, "duplicate", [], { groups: ["own"] }); assert.deepEqual([one.picked.groups, up(one.data, "deep2"), own(one.data, "c2"), one.data.links["c2 > d2"]], [["own2"], "own2", "deep2", "looks up"]);
});

test("a group moves with all in it, and what lands in a group belongs to it", () => {
  const far = act(START, "move", [], { groups: ["own"] }, { dx: 0, dy: 600 }).data;
  assert.deepEqual([far.places.b, far.places.c, far.places.d, far.places.a], [[360, 600, "you"], [360, 840, "you"], [600, 840, "you"], [0, 0]]);
  const inside = act(START, "move", [], { parts: ["a"] }, { dx: 480, dy: 252 }); assert.equal(own(inside.data, "a"), "deep"); assert.deepEqual([inside.said.key, inside.said.y], ["edit_into", "Deep"]);
  const away = act(START, "move", [], { parts: ["d"] }, { dx: 0, dy: 900 }); assert.deepEqual([own(away.data, "d"), away.said.key], [undefined, "edit_alone"]);
});

const told = (data, run, one = data) => Change.plain(one.runs[run].steps).flatMap((step) => (step.run && data.inner[one.parts[step.on]?.inside]?.runs?.[step.run] ? told(data, step.run, data.inner[one.parts[step.on].inside]) : [step.say]));
test("several boxes become one box, and the steps keep their order", () => {
  const { data, picked, said } = act(START, "nest", [], { parts: ["b", "c", "d"] }, { name: "Order service" }), inner = data.inner["order-service"];
  assert.deepEqual([picked.parts, said.n], [["order-service"], 3]);
  assert.deepEqual(Object.keys(inner.parts), ["b", "c", "d"]); assert.deepEqual([inner.groups, inner.parts.c.in], [{ own: "Own", deep: { name: "Deep", in: "own" } }, "deep"]);
  assert.deepEqual(data.links, { "a > order-service": { name: "asks", enters: "b" }, "order-service > e": { name: "sends", enters: "x", leaves: "b" } });
  assert.deepEqual(told(data, "main"), told(START, "main"));
  assert.deepEqual(Change.plain(data.runs.main.steps)[0].without, { "order-service": "stop: nothing works" });
});

test("what is inside goes with its last part, and a copy is a drawing of its own", () => {
  const less = act(START, "remove", ["e"], { parts: ["x"] }).data;
  assert.deepEqual([Object.keys(less.inner.box.parts), less.links["b > e"], less.inner.box.runs, Change.plain(less.runs.main.steps)[4].run], [["y"], { name: "sends" }, {}, undefined]);
  const none = act(less, "remove", ["e"], { parts: ["y"] }); assert.equal(none.said.key, "edit_empty"); assert.equal(none.data.inner, undefined); assert.equal(none.data.parts.f.inside, undefined);
  const mine = act(START, "own", [], { parts: ["f"] }).data, changed = act(mine, "rename", ["f"], { parts: ["x"] }, { name: "Mine" }).data;
  assert.deepEqual([changed.inner.box.parts.x, changed.inner.box2.parts.x], ["X", "Mine"]);
  const first_ = act(START, "add", ["a"], {}, { name: "New" }).data; assert.deepEqual([first_.parts.a, Object.keys(first_.inner.a.parts), first_.inner.a.sizes], [{ name: "A", inside: "a" }, ["new"], 2]);
  // Each new box can get a drawing inside, and no level is the last.
  let down = first_; const way = ["a", "new"];
  while (way.length < 12) { down = act(down, "add", way, {}, { name: `L${way.length}` }).data; way.push(`l${way.length}`); }
  assert.equal(Object.keys(down.inner).length, Object.keys(START.inner).length + 11);
});

test("an arrow turns with its steps, a fact gets its source, and a run goes with its last step", () => {
  const turned = act(START, "turn", [], { links: ["b > e"] }).data; assert.deepEqual(turned.links["e > b"], { name: "sends", leaves: "x" }); assert.equal(Change.plain(act(START, "turn", [], { links: ["a > b"] }).data.runs.main.steps)[0].on, "b > a");
  assert.deepEqual(act(START, "fact", [], { parts: ["a"] }, { name: "speed", value: "12 ms" }).data.parts.a, { name: "A", facts: { speed: ["12 ms", "you said"] } });
  const one = act(START, "step", [], {}, { on: "a > b", name: "Night job" }); assert.deepEqual([one.data.runs["night-job"].steps, one.picked.steps], [[{ on: "a > b", say: "asks" }], [{ run: "night-job", at: 0 }]]);
  assert.deepEqual(Object.keys(act(one.data, "remove", [], { steps: one.picked.steps }).data.runs), ["main"]);
  assert.deepEqual(act(START, "remove", [], { parts: ["d"] }).said, { key: "edit_gone", x: "D", steps: 2 });
  assert.equal(refuse({ ...START, parts: { a: "A" }, groups: {}, links: {}, runs: {}, places: { a: [0, 0] }, inner: undefined }, "remove", [], { parts: ["a"] }), "edit_last_part");
});

test("nobody types a secret into a drawing, and an old one doesn't stop other work", () => {
  const key = ["sk", "live", "9aF3kQ7zLm2XvB8nR4tY6wPc"].join("_");
  assert.equal(refuse(START, "rename", [], { parts: ["a"] }, { name: key }), "edit_secret");
  act({ ...START, title: key }, "rename", [], { parts: ["a"] }, { name: "Fine" });
});
