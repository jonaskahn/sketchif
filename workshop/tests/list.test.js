// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 jonaskahn
"use strict";

const assert = require("node:assert");
const { test } = require("node:test");
const { load } = require("./code.js");

load("en", ["List"]);
const DATA = {
  groups: { shop: "Shop", back: { name: "Back", in: "shop" } },
  parts: { you: "You", web: { name: "Web page", in: "shop" }, db: { name: "Orders", in: "back", kind: "database", inside: "tables" } },
  inner: { tables: { parts: { lines: "Order lines" } } },
};

test("the list has every part, in its group and also inside other parts", () => {
  const rows = List.rows(DATA);
  assert.deepEqual(rows.map((one) => [one.kind, one.path, one.deep]), [["group", "shop", 0], ["part", "web", 1], ["group", "back", 1], ["part", "db", 2], ["part", "db/lines", 3], ["part", "you", 0]]);
  assert.ok(rows.find((one) => one.id === "db").holds);
});

test("a search keeps the groups around what it finds, and no others", () => {
  const find = (text) => List.fits(List.rows(DATA), text).map((one) => one.path);
  assert.deepEqual(find("order lines"), ["shop", "back", "db/lines"]);
  assert.deepEqual(find("database"), ["shop", "back", "db"]);
  assert.deepEqual(find("you"), ["you"]);
  assert.deepEqual(find("nothing like it"), []);
  assert.equal(find(" ").length, List.rows(DATA).length);
});
