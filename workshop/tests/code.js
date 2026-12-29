// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
//
// The page's own code without a page, for the tests: its files in their order, and the script beside them.
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const ROOT = path.join(__dirname, "../.."), SKILL = path.join(ROOT, "skills/sketchif"), ASSETS = path.join(SKILL, "assets");
const FILES = ["Lines", "Shapes", "Views", "Causes", "Runs", "Nest", "Text", "Counts", "Model", "Place", "Route", "Label", "Tree", "Sheet", "Paint", "Steps", "Lanes", "Flow", "Weave", "Process", "Plan", "Doors", "Scene", "Redraw", "Change", "Guard", "Gaps", "Acts"];
const fresh = (name) => { const file = path.join(ASSETS, `${name}.js`); delete require.cache[require.resolve(file)]; return require(file); };

/** Every file as a name that the others find, with the words of this language. */
function load(language = "en", more = []) {
  global.Rules = fresh("rules");
  const own = language === "en" ? "" : fs.readFileSync(path.join(ASSETS, `words-${language}.js`), "utf8"), words = fs.readFileSync(path.join(ASSETS, "words.js"), "utf8"), json = (text) => text.slice(text.indexOf("\n{") + 1, text.indexOf("\n};") + 2);
  const module_ = { exports: {} };
  new Function("module", "Rules", own ? words.replace(json(words), () => JSON.stringify({ ...JSON.parse(json(words)), ...JSON.parse(json(own)) })) : words)(module_, global.Rules);
  global.say = module_.exports;
  for (const name of [...FILES, ...more]) global[name] = fresh(name.toLowerCase());
}

/** What a few lines of Python say, as JSON. `args` stand in `sys.argv` from the third place on. */
function python(code, { args = [], input } = {}) {
  const first = "import json, sys\nsys.dont_write_bytecode = True\nsys.path[:0] = sys.argv[1:3]\n";
  return JSON.parse(execFileSync("python3", ["-c", `${first}${code}`, path.join(SKILL, "scripts"), path.join(ROOT, "workshop"), ...args.map(String)], { encoding: "utf8", maxBuffer: 1e9, input }));
}
/** `make test.wide` checks more made-up systems. */
const systems = (usual) => (process.env.SYSTEMS || usual).split(":").map(Number);

module.exports = { ROOT, ASSETS, load, python, systems };
