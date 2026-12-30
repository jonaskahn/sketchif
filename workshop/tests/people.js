// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// Made-up people: they get a drawing and do something with it, again and again.
"use strict";

const { createHash } = require("node:crypto");
const { ROOT, python } = require("./code.js");

/** Made-up drawings with places, and the examples with everything in them. */
const start = (first, last) => python(`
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
    data["look"]["packs"] = {id_: {"name": id_, "from": "example.org", "licence": "ISC", "notice": "Keep\\nthis."} for id_ in ("first", "second")}
    data["look"]["icons"] = {**data["look"].get("icons", {}), "first/cpu": "M4 4h16v16h-16z", "second/cpu": "fill 0 -960 960 960: M180 -480h600v300h-600z", "first/van": "line 0 0 32 32 2.5: M4 8h20v12h-20z"}
    for n, id_ in enumerate(list(data["parts"])[:3]):
        one = data["parts"][id_]
        data["parts"][id_] = {**({"name": one} if isinstance(one, str) else one), "icon": ("first/cpu", "first/van", "second/cpu")[n]}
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
    ["set", way, pick([part, link, group]), { name: pick(WORDS), kind: pick(["", "Postgres"]), is: pick(["work", "store", "person"]), waits: Boolean(upTo(2)), outside: Boolean(upTo(2)), size: pick(["", "wide", "large"]), colour: pick([null, 0, 3, "#1F55D6", "#FDE68A"]) }],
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
    ["choose", way, {}, { theme: pick(["night", "x"]) }], ["rider", way, {}, { rider: pick([DOT, { ...DOT, name: "Other" }]), riders: [DOT] }], ["dye", way, part, { colour: pick([null, 0, 2, "#0F7C86"]), fills: upTo(2) ? ["#CDE7F0", "#F5E1C8", "#DDEBCF"] : undefined }],
    ["wear", way, part, { icon: pick(ICONS) }], ["pack", way, {}, { pack: pick(["first", "second"]) }],
  ]);
}

module.exports = { start, sorted, digest, dice, level, ways, edit };
