// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const { createHash } = require("node:crypto");
const { ROOT, load, python, systems: range } = require("./code.js");

const [first, last] = range("0:20"), EDITS = Number(process.env.EDITS || 60);
load();
const systems = python(`
from engine.arrange import arrangements
from engine.model import build
from engine.compose import compose
from engine.place import SIZES
from pathlib import Path
from tests.support import random_nested, random_system
from tests.test_flow import random_process
from tests.test_trees import random_causes, random_tree
out = []
LOOK = {key: value for key, value in json.loads((Path(sys.argv[5]) / "examples" / "kubernetes.json").read_text("utf-8"))["look"].items() if key != "icons"}
def give(data):
    data["look"] = {**LOOK, **data.get("look", {})}
    data["looks"] = {"night": {**LOOK, "name": "Another one"}}
    big = build(data)
    for one, short in [(big, data), *((big.inner[k], v) for k, v in (data.get("inner") or {}).items())]:
        short["places"] = {k: [b.x, b.y] for k, b in (compose(one).boxes if one.shape == "tree" or one.places else arrangements(one, 1, 1)[0]).items()}
        short["sizes"] = SIZES
    out.append(data)
for name in ("travel-approval", "course-move", "kubernetes"):
    give(json.loads((Path(sys.argv[5]) / "examples" / f"{name}.json").read_text("utf-8")))
for seed in range(int(sys.argv[3]), int(sys.argv[4])):
    data = random_process(seed) if seed % 7 == 6 else random_nested(seed) if seed % 2 else random_system(seed) if seed % 4 else random_causes(seed) if seed % 8 else random_tree(seed, seed % 3)
    give(data)
print(json.dumps(out))`, { args: [first, last, ROOT] });
const sorted = (value) => JSON.stringify(value, (key, one) => (one && typeof one === "object" && !Array.isArray(one) ? Object.fromEntries(Object.keys(one).sort().map((k) => [k, one[k]])) : one));
const digest = (value) => createHash("sha256").update(sorted(value)).digest("hex");

function dice(seed) {
  let state = seed * 2654435761 >>> 0;
  const next = () => { state = (state + 0x6D2B79F5) >>> 0; let t = Math.imul(state ^ state >>> 15, 1 | state); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const upTo = (n) => Math.floor(next() * n), pick = (list) => list[upTo(list.length)];
  return { upTo, pick, some: (list, n) => { const left = [...list]; return Array.from({ length: Math.min(n, left.length) }, () => left.splice(upTo(left.length), 1)[0]); } };
}
const level = (data, way) => way.reduce((one, id) => data.inner?.[one?.parts[id]?.inside], data);
const ways = (data) => { const out = [[]]; for (const way of out) for (const id of Object.keys(level(data, way)?.parts || {})) if (level(data, way).parts[id]?.inside) out.push([...way, id]); return out; };
const DOT = { name: "Dot", why: "Small", path: "M6 12h12" }, ICONS = [{ box: 24, paths: ["M3 3h18"] }, "M4 4h16v16H4z"];
const WORDS = ["Order book", "Größe", "注文を受ける", "API", "", "A much longer name than anybody would like to read in a box"];

/** One made-up edit: [name, path, picked, more]. Some of them can't be done, and that is fine. */
function edit(data, { upTo, pick, some }, clip) {
  const way = pick(ways(data)), one = level(data, way), parts = Object.keys(one.parts), groups = Object.keys(one.groups || {}), links = Object.keys(one.links || {}), runs = Object.keys(one.runs || {});
  const many = { parts: some(parts, 1 + upTo(4)), groups: groups.length && upTo(3) === 0 ? [pick(groups)] : [] }, part = { parts: [pick(parts)] }, link = links.length ? { links: [pick(links)] } : {}, group = groups.length ? { groups: [pick(groups)] } : {};
  const run = runs.length ? pick(runs) : undefined, step = run ? { steps: [{ run, at: upTo(Change.plain(one.runs[run].steps).length) }] } : {}, at = [upTo(1200) - 100, upTo(900) - 100];
  const nameless = upTo(4) ? pick(parts) : parts[0];
  return pick([
    ["add", way, {}, { name: pick(WORDS), at, from: upTo(2) ? pick(parts) : undefined, kind: upTo(2) ? "store" : "" }],
    ["add", [...way, nameless], {}, { name: pick(WORDS), at }],
    ["set", way, pick([part, link, group]), { name: pick(WORDS), kind: pick(["", "Postgres"]), is: pick(["work", "store", "person"]), waits: Boolean(upTo(2)), outside: Boolean(upTo(2)), size: pick(["", "wide", "large"]), colour: pick([null, 0, 3]) }],
    ["remove", way, pick([part, many, link, group, step])], ["remove", way, part],
    ["link", way, {}, { from: pick(parts), to: pick(parts), name: pick(WORDS) }], ["turn", way, link],
    ["group", way, many, { name: pick(WORDS) }], ["ungroup", way, group], ["into", way, many, { group: pick(groups.length ? groups : ["x"]) }], ["out", way, many],
    ["move", way, pick([part, many, group]), { dx: upTo(900) - 450, dy: upTo(900) - 450 }], ["move", way, part, { dx: upTo(300) - 150, dy: upTo(300) - 150 }],
    ["align", way, many, { how: pick(["left", "middle", "right", "top", "centre", "bottom"]) }], ["spread", way, many, { how: pick(["across", "down"]) }], ["tidy", way, upTo(2) ? many : {}],
    ["duplicate", way, many], ["paste", way, {}, { clip, dx: 24, dy: 24 }], ["nest", way, many, { name: pick(WORDS) }], ["hollow", way, part], ["own", way, part],
    ["fact", way, pick([part, link]), { name: "speed", value: pick(["12 ms", "", null]) }], ["source", way, { parts: [parts.find((id) => one.parts[id]?.facts?.speed) || parts[0]] }, { name: "speed", source: pick(["app.yml:12", ""]) }],
    ["title", way, {}, { name: pick(WORDS) }], ["look", way, {}, { effect: pick(["ink", null]) }],
    ["step", way, {}, { run: upTo(3) ? run : undefined, on: links.length && upTo(3) ? pick(links).replace(" > ", pick([" > ", " < "])) : pick(parts), say: pick(WORDS), takes: "5 ms" }],
    ["step set", way, step, { say: pick(WORDS), takes: pick(["3 s", "", "soon"]), without: upTo(2) ? { [pick(parts)]: pick(["stop: nobody can work", "go on", ""]) } : undefined }],
    ["step move", way, step, { by: pick([1, -1]) }], ["run", way, {}, { run: run || "x", name: pick(WORDS) }],
    ["choose", way, {}, { theme: pick(["night", "x"]) }], ["rider", way, {}, { rider: pick([DOT, { ...DOT, name: "Other" }]), riders: [DOT] }], ["dye", way, part, { colour: pick([null, 0, 2]), fills: upTo(2) ? ["#CDE7F0", "#F5E1C8", "#DDEBCF"] : undefined }],
    ["wear", way, part, { icon: pick(ICONS) }], ["pack", way, {}, { pack: pick(["first", "second"]) }],
  ]);
}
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
  assert.equal(refuse(act(first_, "add", ["a", "new"], {}, { name: "Two" }).data, "add", ["a", "new", "two"], {}, { name: "Three" }), "edit_deepest");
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
