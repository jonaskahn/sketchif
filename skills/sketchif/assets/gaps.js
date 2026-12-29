/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What the script refuses in a tree until somebody repairs it: numbers that don't add up, a question without
 * its answers, and a cause that stands alone. People take a box away, and then one of these is open.
 * The page lets them go on and says it. The twin of `problems` in `counts.py`, `questions.py` and `causes.py`. */
const Gaps = (() => {
  "use strict";
  /** Every box where something is open: [{ id, key }], with the key of the words about it. */
  function find(drawing) {
    const out = new Map(), into = new Map(), found = [];
    for (const id of drawing.parts.keys()) { out.set(id, []); into.set(id, []); }
    for (const link of drawing.links.values()) { out.get(link.start).push(link); into.get(link.end).push(link); }
    for (const [id, part] of drawing.parts) {
      if (!adds(drawing, part, into, out)) found.push({ id, key: "edit_gap_numbers" });
      if (part.mark === "question" && !asked(id, out)) found.push({ id, key: "edit_gap_answers" });
    }
    const tree = drawing.causes;
    for (const [id, causes] of tree?.causes || []) {
      const needs = tree.needs[id] ?? null;
      if (causes.length === 1 || (needs !== null && !causes.length) || (Number.isInteger(needs) && needs > causes.length)) found.push({ id, key: "edit_gap_causes" });
    }
    return found;
  }

  const number = (value) => (value === undefined || value === null ? null : Causes.pair(value)[0] ?? null);
  /** How many go this way: its own count, or that of the box when no other way leads there. */
  function flow(link, { parts }, into) {
    if (link.count !== undefined && link.count !== null) return number(link.count);
    return into.get(link.end).length === 1 ? parts.get(link.end).tally?.number ?? null : null;
  }
  const sum = (all) => all.reduce((one, two) => one + (two ?? 0), 0);
  function adds(drawing, part, into, out) {
    const have = part.tally?.number ?? null, off = (known, total) => sum(known) > total || (known.length > 0 && !known.includes(null) && sum(known) < total);
    if (have !== null && [into, out].some((ways) => off(ways.get(part.id).map((link) => flow(link, drawing, into)), have))) return false;
    for (const link of into.get(part.id)) {
      const left = flow(link, drawing, into), whys = link.why && !Array.isArray(link.why) ? Object.values(link.why).map(number) : [];
      if (left !== null && whys.length && off(whys, left)) return false;
    }
    return sum(into.get(part.id).map((link) => number(link.share))) <= 100.5;
  }
  /** Two answers at least, each with a name of its own, and some way comes to an end. */
  function asked(id, out) {
    const names = out.get(id).map((link) => link.name), seen = new Set(), waiting = [id];
    while (waiting.length) { const at = waiting.pop(); if (!out.get(at).length) break; if (!seen.has(at)) { seen.add(at); waiting.push(...out.get(at).map((link) => link.end)); } if (!waiting.length) return false; }
    return names.length > 1 && names.every(Boolean) && new Set(names).size === names.length;
  }

  return { find };
})();
if (typeof module === "object") module.exports = Gaps;
