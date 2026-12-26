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

  return { LINK, STEP, kindOf, waysOf, plain, copy, same, between, apply, holds };
})();
if (typeof module === "object") module.exports = Change;
