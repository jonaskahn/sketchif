// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const { ROOT, load, python, systems } = require("./code.js");

const [first, last] = systems("0:10");

// Every view of every real drawing, and of some made-up ones, as the script writes it into a page.
// From right to left, the page turns the finished picture. So here both sides stop before that.
const VIEWS = `
import random
from dataclasses import replace
from pathlib import Path
from engine.arrange import arrangements
from engine.compose import compose
from engine.look import full_look
from engine.model import build
from engine.nest import levels
from engine.paint import paint
from engine.place import SIZES
from engine.views import VIEWS, things
from engine.words import speaking
from formats.page import BARE
from formats.scene import scenes
from tests.support import random_nested, random_system
from tests.test_flow import random_process
from tests.test_trees import random_causes, random_tree
root, first, last, language = Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
out = []
def add(name, data):
    drawing = build(data)
    look = full_look({**BARE, "icons": drawing.look.get("icons") or {}}, drawing.groups)
    ink = {key: f"var(--{key})" for key in look["day"]}
    first, sheets = len(out), []
    for i, one in enumerate(levels(drawing)):
        sheet = compose(one)
        one.source["places"], one.source["sizes"] = {k: [b.x, b.y] for k, b in sheet.boxes.items()}, SIZES
        sheet = compose(replace(one, places=one.source["places"], sizes=SIZES))
        sheets.append(sheet)
        views = [["map", "", paint.__wrapped__(one, sheet, look, ink)]]
        for view, own in VIEWS.items():
            for id_, thing in things(one, view).items():
                views.append([view, id_, own.paint.__wrapped__(one, thing, look, ink, f"{view}-{id_}")])
        out.append({"name": f"{name} {i}", "id": [None, *drawing.inner][i], "data": drawing.source, "views": views,
            "icons": look["icons"], "groups": len(drawing.groups), "looks": [full_look(l, drawing.groups) for l in drawing.looks.values()]})
    for row, (_, scene) in zip(out[first:], scenes(drawing, *sheets[:1], sheets[1:]).values()):
        row["scene"] = scene
with speaking(language):
    for path in [*sorted(root.glob("examples/*.json")), *sorted(root.glob("workshop/tests/drawings/*.json")), *sorted(root.glob("workshop/tests/small/*.json"))]:
        data = json.loads(path.read_text("utf-8"))
        if data.get("language", "en") == "en":
            add(path.name, {**data, "language": language})
    for seed in range(first, last):
        made = [random_system, random_nested, random_causes, random_tree, random_process][seed % 5](seed)
        pick, parts, links = random.Random(seed), made.get("parts", {}), made.get("links", {})
        for id_ in parts:
            if pick.random() < 0.5:
                parts[id_] = {**(parts[id_] if isinstance(parts[id_], dict) else {"name": parts[id_]}), "is": pick.choice(["work", "store", "person", "screen", "queue", "door", "question"]), "outside": pick.random() < 0.2, **pick.choice([{}, {"size": "wide"}, {"size": "large"}]), "facts": {"owner": pick.choice(["Ann", "Bo", ""]), "speed": [pick.choice(["3 ms", "a long text about how fast it is on a good day"]), "x"]}}
        if links and "runs" not in made and seed % 5 < 2:
            made["show"] = pick.choice(["owner", "speed"])
            keys = pick.sample(list(links), min(6, len(links)))
            steps = [{"on": key.replace(" > ", pick.choice([" > ", " < "])), "say": f"Step about {key}", "takes": pick.choice(["3 ms", "2 s", ""]), "without": {key.split(" ")[0]: pick.choice(["stop: nothing works", "go on", "go on: a slow day"])}} for key in keys]
            steps = [{k: v for k, v in step.items() if v} for step in steps]
            if len(steps) > 4:
                steps = [steps[0], {pick.choice(["together", "in turn"]): [steps[1:3], steps[3:4]], **({"wait": "first"} if seed % 2 else {})}, *steps[4:]]
            made["runs"] = {"main": {"name": "Main run", "steps": steps}}
        try:
            add(f"system {seed}", {**made, "language": language})
        except Exception as error:
            if type(error).__name__ != "DrawingError":
                raise
print(json.dumps(out))`;

const PAINT = {
  map: (drawing, id, own) => Paint.map(drawing, Sheet.fill(drawing, Sheet.boxes(drawing)), own),
  steps: (drawing, id, own) => Steps.paint(drawing, id, own),
  lanes: (drawing, id, own) => Lanes.paint(drawing, id, own),
  plan: (drawing, id, own, svg) => {  // the old picture, with the names taken out
    const plain = (text) => text.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&"), words = JSON.parse(plain(/ data-words='([^']*)'/.exec(svg)[1]));
    for (const row of Object.values(words.rows)) row[1] = [];
    return Plan.paint(drawing, id, { words, said: plain(/<desc [^>]*>([^<]*)</.exec(svg)[1]) });
  },
  process: (drawing, id) => Process.paint(drawing, id),
};
/** The first place where two texts differ, with a little around it. Python rounds a half to the even
 *  side, and JavaScript rounds it up. So the last digit of a place can be another one. */
function apart(mine, theirs) {
  const number = /-?\d+\.\d+/g, near = [...theirs.matchAll(number)].map(Number), own = [...mine.matchAll(number)].map(Number);
  if (mine.replace(number, "#") === theirs.replace(number, "#") && own.every((n, i) => Math.abs(n - near[i]) < 1.1 * 10 ** (Math.ceil(Math.log10(Math.abs(n) + 1)) - 6))) return "";
  let at = 0;
  while (mine[at] === theirs[at]) at += 1;
  return `page:   …${mine.slice(Math.max(0, at - 90), at + 130)}\nscript: …${theirs.slice(Math.max(0, at - 90), at + 130)}`;
}
function check(all) {
  const seen = {};
  for (const { name, id: inner, data, views, icons, groups, looks, scene } of all) {
    const drawing = Model.of(data, inner);
    assert.deepEqual(JSON.parse(JSON.stringify(Scene.of(drawing, Sheet.fill(drawing, Sheet.boxes(drawing)), data))), scene, `what ${name} shows`);
    for (const [view, id, svg] of views) {
      if (!PAINT[view]) continue;
      const wrong = apart(PAINT[view](drawing, id, { icons, groups, looks }, svg), svg);
      assert.ok(!wrong, `${view} ${id} of ${name}\n${wrong}`);
      seen[view] = (seen[view] || 0) + 1;
    }
  }
  return seen;
}

test("the page draws every view like the script, letter by letter, and its files show the same", () => {
  load();
  const seen = check(python(VIEWS, { args: [ROOT, first, last, "en"] }));
  for (const view of Object.keys(PAINT)) assert.ok(seen[view] > 1, `${view}: ${seen[view]}`);
});

for (const language of ["ar", "ja"]) test(`it does so in this language, too: ${language}`, () => {
  load(language);
  check(python(VIEWS, { args: [ROOT, 0, 0, language] }));
});

test("a whole page is drawn again as the script wrote it", () => {
  load();
  const pages = python(`
import re
from pathlib import Path
from engine.compose import compose
from engine.look import look_for_page
from engine.model import build
from engine.nest import levels
from engine.place import SIZES
from formats.page import to_page
out = []
for name in ("kubernetes", "course-move", "travel-approval", "argo-cd"):
    drawing = build(json.loads(Path(sys.argv[3], "examples", f"{name}.json").read_text("utf-8")))
    for one in levels(drawing):
        one.source["places"], one.source["sizes"] = {id_: [box.x, box.y] for id_, box in compose(one).boxes.items()}, SIZES
    drawing = build(drawing.source)
    page = to_page(drawing, compose(drawing), [compose(one) for one in drawing.inner.values()])
    stage, _, rest = page.partition("</main>")
    stage = stage.partition('id="stage"')[2].partition(">")[2].partition('<nav id="trail"')[0]
    cut = lambda text: re.findall(r'<div data-view="(\\w+)"(?: data-(?:run|item)="([^"]*)")?[^>]*>(<svg.*?</svg>)</div>', text, re.S)
    inner = {id_: cut(text) for id_, text in re.findall(r'<div data-drawing="([^"]+)">(.*?</svg></div>)</div>', rest, re.S)}
    out.append([name, drawing.source, {"": cut(stage), **inner}])
print(json.dumps(out))`, { args: [ROOT] });
  const plain = (text) => text.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
  for (const [name, data, levels] of pages) for (const [id, theirs] of Object.entries(levels)) {
    const old = new Map(theirs.filter(([view]) => view === "plan").map(([, item, svg]) => [item, { words: JSON.parse(plain(/ data-words='([^']*)'/.exec(svg)[1])), said: plain(/<desc [^>]*>([^<]*)</.exec(svg)[1]) }]));
    const { sheets } = Redraw.level(data, id || null, old);
    assert.deepEqual(sheets.map((one) => [one.view, one.item || ""]), theirs.map(([view, item]) => [view, item]), `${name} ${id}`);
    sheets.forEach((one, n) => assert.equal(apart(one.svg, theirs[n][2]), "", `${name} ${id} ${one.view}`));
  }
});

test("the looks of a page are the same from the script and in the page", () => {
  load();
  global.Skin = require("../../skills/sketchif/assets/skin.js");
  const all = python(`
import random
from pathlib import Path
from engine.model import build
from formats.page import _looks
out = []
for path in sorted(Path(sys.argv[3], "examples").glob("*.json")):
    data = json.loads(path.read_text("utf-8"))
    for n in range(6):
        pick, look = random.Random(f"{path.stem} {n}"), dict(data["look"])
        if n:
            look.pop("groups", None)
            look["colour"] = pick.choice(["role", "group", "own"])
            look["day"] = {k: f"#{pick.randrange(1 << 24):06X}" for k in pick.choice([("page", "ink", "signal"), ("page", "ink", "signal", "box"), ("page", "ink", "signal", "line", "quiet")])}
            look["night"] = pick.choice([None, {}, {"page": "#101214"}, {"page": "#101214", "ink": "#EEEEEE", "signal": "#FF9900"}])
            if not look["night"]:
                look.pop("night")
            for name in pick.sample(["corner", "line", "bend", "fills", "zones", "paper", "rider"], 3):
                look.pop(name, None)
        source = {**data, "look": look}
        try:
            out.append([source, _looks(build(source))["looks"]])
        except Exception:
            continue
print(json.dumps(out))`, { args: [ROOT] });
  assert.ok(all.length > 60, String(all.length));
  for (const [data, looks] of all) assert.deepEqual(JSON.parse(JSON.stringify(Redraw.looks(data))), looks, data.title);
});
