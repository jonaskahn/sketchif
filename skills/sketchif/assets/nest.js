/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Drawings inside drawings, without any picture: which part holds which drawing, and what a stop
 * inside does to the drawing around it. A place is a path, like "sched/filter", because one inner
 * drawing can be used twice and be broken in only one of the two. */
const Nest = (() => {
  "use strict";
  const under = (path, id) => (path ? `${path}/${id}` : id);

  /** Every place of the data: the big drawing is "", and "sched/filter" is two levels inside. */
  function open(data) {
    const opened = new Map(), places = new Map();
    const drawing = (id) => {
      if (opened.has(id)) return opened.get(id);
      const source = id === null ? data : data.inner[id], full = { source, ...Runs.open(source) };
      opened.set(id, full);
      for (const run of full.runs.values()) for (const step of run.steps) {
        const holds = step.part && full.parts.get(step.part)?.inside;
        if (!holds) continue;
        const inside = drawing(holds), small = inside.runs.get(step.run) || inside.runs.values().next().value;
        if (!small) continue;
        step.small = small.id;
        // Nobody wrote how long it takes, so it takes as long as the steps inside.
        if (step.ms === null) { const ends = Runs.clock(small); if (ends.length && ends.at(-1).sure && ends.total) { step.ms = ends.total; step.summed = true; } }
      }
      return full;
    };
    const visit = (path, id, up, part) => {
      const full = drawing(id), name = up === null ? data.title || "Untitled" : places.get(up).parts.get(part).name;
      places.set(path, { path, id, up, part, name, depth: up === null ? 0 : places.get(up).depth + 1, ...full });
      for (const one of full.parts.values()) if (one.inside) visit(under(path, one.id), one.inside, path, one.id);
    };
    visit("", null, null, null);
    return places;
  }

  /** How far two places go the same way down: "a/b" for "a/b/c" and "a/b/d/e". */
  function shared(one, other) {
    const a = one.split("/"), b = other.split("/"), out = [];
    while (out.length < Math.min(a.length, b.length) && a[out.length] === b[out.length]) out.push(a[out.length]);
    return out.join("/");
  }
  /** The box of the drawing at `from` that leads down to the place `to`. */
  const below = (from, to) => to.slice(from ? from.length + 1 : 0).split("/")[0];

  /** The way down to a place, the big drawing first. */
  const trail = (places, path) => { const out = []; for (let at = places.get(path); at; at = places.get(at.up)) out.unshift(at); return out; };
  /** The nearest box around this place that is off. Then nothing in here works. */
  const asleep = (places, path, off) => trail(places, path).slice(1).find((place) => off.has(place.path)) || null;

  /** Follow a run while some parts are off, here or in any drawing inside. `off` has whole paths.
   *  A part whose own work stopped inside doesn't work any more for the rest of this run. */
  function walk(places, path, run, off) {
    const here = places.get(path), inside = new Map(), down = new Map();
    run.steps.forEach((step, i) => {
      if (!step.small || off.has(under(path, step.part))) return;
      const place = places.get(under(path, step.part)), out = walk(places, place.path, place.runs.get(step.small), off);
      if (out.result === "works") return;
      inside.set(i, { ...out, place, run: step.small });
      if (out.result !== "works differently") down.set(step.part, Math.min(i, down.get(step.part) ?? Infinity));
    });
    const door = (step, id) => { const link = step.link && here.links.get(step.link); return link && (link.start === id ? link.leaves : link.enters); };
    const gone = (i, id) => {
      const whole = under(path, id), way = door(run.steps[i], id);
      return off.has(whole) || i > (down.get(id) ?? Infinity) || Boolean(way && off.has(under(whole, way)));
    };
    const out = Runs.walk(run, off, { gone, inside });
    for (const i of inside.keys()) if (out.end !== null && i > out.end) inside.delete(i);
    return { ...out, inside };
  }

  /** Where it really stops: the way from this run down to the step that broke. */
  function bottom(out) {
    const way = [];
    for (let at = out; at?.small; at = at.small) way.push({ place: at.small.place, end: at.small.end, run: at.small.run });
    return way;
  }

  /** Where the drawings around this one come in and go out: [{ door, other, beyond, in, out }]. `other` is the part
   *  next to this box. When the drawing around that one reaches it, `beyond` is the name from there. An arrow from
   *  further out that ends at this very box goes on into it. */
  function doors(places, path) {
    const place = places.get(path), found = new Map();
    if (!path) return [];
    const up = places.get(place.up), outer = doors(places, up.path), run = place.runs.values().next().value, first = run?.steps[0].needs[0], last = run?.steps.at(-1).needs.at(-1);
    const add = (door, other, beyond, into, out) => {
      if (!place.parts.has(door)) return;
      const key = `${door} ${other}`, old = found.get(key);
      found.set(key, { door, other, beyond: old && old.beyond !== beyond ? null : beyond, in: into || Boolean(old?.in), out: out || Boolean(old?.out) });
    };
    for (const link of up.links.values()) {
      const into = link.end === place.part;
      if (!into && link.start !== place.part) continue;
      const id = into ? link.start : link.end, far = new Set(outer.filter((one) => one.door === id && (into ? one.in : one.out)).map((one) => one.other));
      add((into ? link.enters : link.leaves) || (into ? first : last), up.parts.get(id).name, far.size === 1 ? [...far][0] : null, into || Boolean(link.answer), !into || Boolean(link.answer));
    }
    for (const one of outer) if (one.door === place.part) add(one.in ? first : last, one.other, one.beyond, one.in, one.out);
    return [...found.values()];
  }

  return { open, trail, asleep, walk, bottom, doors, under, shared, below };
})();
if (typeof module === "object") module.exports = Nest;
