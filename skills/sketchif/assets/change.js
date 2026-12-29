/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Small changes instead of whole files, in the form that `change` of the script takes: null removes
 * something. The twin of `change.py`: what belonged to a part that is gone goes too. */
const Change = (() => {
  "use strict";
  const LINK = /^(\S+) > (\S+?)(?: #(\S+))?$/, STEP = /^(\S+) ([<>]) (\S+?)(?: #(\S+))?$/, KINDS = ["together", "in turn"];
  const copy = (value) => (value === undefined ? undefined : JSON.parse(JSON.stringify(value)));
  const table = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
  const kindOf = (raw) => KINDS.find((word) => word in raw);
  const waysOf = (raw) => raw[kindOf(raw)].map((way) => [way].flat());
  /** Every plain step of a list, also those in the ways of a split. */
  const plain = (steps) => (steps || []).flatMap((raw) => (kindOf(raw) ? waysOf(raw).flat() : [raw]));

  function merge(target, patch) {
    if (!table(patch)) return copy(patch);
    const out = typeof target === "string" ? { name: target } : table(target) ? target : {};
    for (const [key, value] of Object.entries(patch)) {
      if (value === null) delete out[key];
      else out[key] = table(value) && key in out ? merge(out[key], value) : copy(value);
    }
    return out;
  }

  const same = (a, b) => a === b || (Array.isArray(a) ? Array.isArray(b) && a.length === b.length && a.every((one, i) => same(one, b[i]))
    : table(a) && table(b) && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every((key) => key in b && same(a[key], b[key])));
  /** The change that makes `after` out of `before`, or null when they are the same. */
  function between(before, after) {
    const out = {};
    for (const key of Object.keys(before)) if (!(key in after)) out[key] = null;
    for (const [key, value] of Object.entries(after)) {
      if (!(key in before)) out[key] = copy(value);
      else if (!same(before[key], value)) out[key] = table(before[key]) && table(value) ? between(before[key], value) : copy(value);
    }
    return Object.keys(out).length ? out : null;
  }

  /** The data after a change. The data before stays as it is. */
  function apply(before, patch) {
    const after = merge(copy(before), patch);
    tidy(before, after);
    if (!table(after.inner)) return after;
    const old = before.inner || {}, lost = {}, ended = {};
    for (const [id, one] of Object.entries(after.inner)) {
      if (!old[id]) continue;
      lost[id] = Object.keys(old[id].parts || {}).filter((part) => !(part in (one.parts || {})));
      tidy(old[id], one);
      ended[id] = Object.keys(old[id].runs || {}).filter((run) => !(run in (one.runs || {})));
    }
    // A drawing goes with the last box that holds it, and a door goes with its part.
    const all = () => [after, ...Object.values(after.inner)];
    for (const one of all()) doors(one, lost);
    for (const [one, was] of [[after, before], ...Object.keys(after.inner).filter((id) => old[id]).map((id) => [after.inner[id], old[id]])]) emptied(one, Object.keys(holds(was)).filter((id) => !(id in holds(one))), ended);
    for (let loose = [null]; loose.length;) {
      const held = new Set(all().flatMap((one) => Object.values(holds(one))));
      loose = Object.keys(after.inner).filter((id) => id in old && !held.has(id));
      loose.forEach((id) => delete after.inner[id]);
    }
    if (table(after.inside) && !("inside" in patch)) after.inside = Object.fromEntries(Object.entries(after.inside).filter(([path]) => path === "*" || there(after, path)));
    if (!Object.keys(after.inner).length) delete after.inner;
    return after;
  }

  /** Which part holds which drawing: { part: drawing }. */
  const holds = (one) => Object.fromEntries(Object.entries(one.parts || {}).filter(([, part]) => part?.inside).map(([id, part]) => [id, part.inside]));
  const there = (data, path) => Boolean(path.split("/").reduce((one, id) => one && data.inner[holds(one)[id]], data));
  function doors(one, lost) {
    const held = holds(one);
    for (const [key, link] of Object.entries(one.links || {})) {
      const [, start, end] = LINK.exec(key) || [];
      if (start && table(link)) for (const [door, id] of [["leaves", start], ["enters", end]]) if (lost[held[id]]?.includes(link[door])) delete link[door];
    }
  }

  /** A box that holds no drawing any more has no doors, and no run inside for its steps. And no step opens a run
   *  that isn't there any more: `ended` has those of each drawing inside. */
  function emptied(one, boxes, ended) {
    const held = holds(one);
    for (const [key, link] of Object.entries(one.links || {})) {
      const [, start, end] = LINK.exec(key) || [];
      if (start && table(link)) for (const [door, id] of [["leaves", start], ["enters", end]]) if (boxes.includes(id)) delete link[door];
    }
    for (const run of Object.values(one.runs || {})) for (const step of plain(run.steps)) if (boxes.includes(step.on) || ended[held[step.on]]?.includes(step.run)) delete step.run;
  }

  /** One drawing after a change: places, arrows and steps go with their part. */
  function tidy(before, after) {
    const gone = Object.keys(before.parts || {}).filter((id) => !(id in (after.parts || {}))), was = Object.keys(before.links || {});
    for (const id of gone) if (after.places) delete after.places[id];
    for (const key of Object.keys(after.links || {})) {
      const [, start, end] = LINK.exec(key) || [];
      if (was.includes(key) && (gone.includes(start) || gone.includes(end))) delete after.links[key];
    }
    const possible = ({ on }) => {
      const [, start, , end, more] = STEP.exec(on) || [], key = `${start} > ${end}${more ? ` #${more}` : ""}`;
      return start ? key in (after.links || {}) || !was.includes(key) : !gone.includes(on);
    };
    for (const [id, run] of Object.entries(after.runs || {})) {
      const steps = run.steps || [], kept = left(steps, possible);
      for (const step of plain(kept)) for (const part of gone) if (step.without) delete step.without[part];
      if (plain(kept).length === plain(steps).length) continue;
      run.steps = kept;
      if (!kept.length) delete after.runs[id];
    }
    named(before, after, gone);
  }
  /** A process and a plan let go of the parts and runs that aren't there any more. */
  function named(before, after, gone) {
    const [runs, groups] = ["runs", "groups"].map((name) => Object.keys(before[name] || {}).filter((id) => !(id in (after[name] || {}))));
    for (const [id, one] of Object.entries(after.processes || {})) {
      if (Array.isArray(one.runs)) { one.runs = one.runs.filter((run) => !runs.includes(run)); if (!one.runs.length) delete after.processes[id]; }
      for (const [key, ask] of Object.entries(one.asks || {})) {
        if (gone.includes(key.split(" ")[0])) delete one.asks[key];
        else for (const run of runs) if (table(ask)) delete ask.ways?.[run];
      }
    }
    for (const plan of Object.values(after.plans || {})) for (const row of Object.values(plan.rows || {})) for (const name of ["by", "part"]) if (gone.includes(row[name]) || groups.includes(row[name])) delete row[name];
  }
  /** The steps that are still possible. A split with one way left is a plain list again. */
  function left(steps, good) {
    return steps.flatMap((raw) => {
      const kind = kindOf(raw);
      if (!kind) return good(raw) ? [raw] : [];
      const ways = waysOf(raw).map((way) => way.filter(good)).filter((way) => way.length);
      return ways.length > 1 ? [{ ...raw, [kind]: ways }] : ways[0] || [];
    });
  }

  /* ---------- two people changed the same drawing ---------- */
  const TABLES = ["inner", "groups", "parts", "links", "runs", "places"];
  const full = (value) => (typeof value === "string" ? { name: value } : value);
  /** The value at a place of the data. Without one, it's undefined. */
  const get = (data, path) => path.reduce((one, step) => { const at = full(one); return table(at) && Object.hasOwn(at, step) ? at[step] : undefined; }, data);
  function put(patch, path, value) { const last = path.at(-1); path.slice(0, -1).reduce((one, step) => (one[step] ??= {}), patch)[last] = value; }
  /** Short and full forms say the same, and so do an empty field and none. */
  function short(value) {
    if (value === undefined || value === null) return null;
    if (!table(value)) return value;
    const out = Object.fromEntries(Object.entries(value).filter(([, one]) => one !== null && one !== "" && !(table(one) && !Object.keys(one).length)).map(([key, one]) => [key, short(one)]));
    return Object.keys(out).length === 1 && "name" in out ? out.name : out;
  }
  /** Every single change: [path, before, after]. A table that was there before goes on inside. */
  const leaves = (patch, was, path = []) => Object.entries(patch).flatMap(([key, now]) => (table(now) && table(was[key]) ? leaves(now, was[key], [...path, key]) : key === "sizes" ? [] : [[[...path, key], was[key] ?? undefined, now ?? undefined]]));
  /** What a change needs and the drawing has no more: the entry around a field, the ends of an arrow, or a group. */
  function missing(data, patch, path, now) {
    const needs = [], around = path[0] === "inner" ? path.slice(0, 2) : [], table_ = path.at(-2);
    for (let n = 0; n < path.length - 1 && TABLES.slice(0, 5).includes(path[n]); n += 2) if (n + 2 < path.length) needs.push(path.slice(0, n + 2));
    if (table_ === "links") needs.push(...path.at(-1).split(" #")[0].split(" > ").map((end) => [...around, "parts", end]));
    if (table_ === "places") needs.push([...path.slice(0, -2), "parts", path.at(-1)]);
    const up = table(now) ? now.in : path.at(-1) === "in" ? now : undefined;
    if (typeof up === "string") needs.push([...around, "groups", up]);
    return needs.some((need) => get(data, need) === undefined && !get(patch, need));
  }
  /** True when a group would stand in itself: one side put A into B, and the other one B into A. */
  function circle(data, patch, path, now) {
    const around = path[0] === "inner" ? path.slice(0, 2) : [], own = path.slice(around.length), up = table(now) ? now.in : own[2] === "in" ? now : undefined, seen = [];
    if (own[0] !== "groups") return false;
    for (let at = up; typeof at === "string" && !seen.includes(at);) {
      if (at === own[1]) return true;
      seen.push(at);
      const fresh = get(patch, [...around, "groups", at, "in"]);
      at = fresh === undefined ? get(data, [...around, "groups", at, "in"]) : fresh;
    }
    return false;
  }
  /** A whole drawing is the same wherever its boxes stand: only the page writes their places into it. */
  const still = (path, value) => {
    const bare = ({ places: _, sizes: __, ...rest }) => rest;
    if (path[0] !== "inner" || path.length > 2 || !table(value)) return short(value);
    return short(path.length === 2 ? bare(value) : Object.fromEntries(Object.entries(value).map(([id, one]) => [id, bare(one)])));
  };
  /** Put the changes of one side into the data that the other side may have changed: { data, clashes, lost }. The data has
   *  the old value still, or the new one already, or something else. That is a clash, and with `mine` the changes count.
   *  Then `lost` has those that have no place any more. What needs another change waits for it: a group goes into
   *  a new group after that one is there. The twin of `join.py`. */
  function join(data, { patch, was }, mine = false) {
    const out = {}, clashes = [], lost = [], order = ([path]) => { const n = TABLES.indexOf(path[0] === "inner" && path.length > 2 ? path[2] : path[0]); return n < 0 ? TABLES.length : n; };
    let todo = leaves(patch, was).sort((a, b) => order(a) - order(b)), waits = [], more = true;
    while (todo.length && more) {
      more = false; waits = [];
      for (const one of todo) {
        const [path, old, now] = one, here = still(path, get(data, path)), free = path.includes("places") || same(here, still(path, old));
        if (same(here, still(path, now))) continue;
        if (now !== undefined && (missing(data, out, path, now) || circle(data, out, path, now))) { waits.push(one); continue; }
        if (free || mine) { put(out, path, now ?? null); more = true; } else clashes.push(path);
      }
      todo = waits;
    }
    (mine ? lost : clashes).push(...waits.map(([path]) => path));
    return { data: clashes.length || !Object.keys(out).length ? data : apply(data, out), clashes, lost };
  }

  return { join, LINK, STEP, kindOf, waysOf, plain, copy, same, between, apply, holds };
})();
if (typeof module === "object") module.exports = Change;
