/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * One drawing in the full form that the page needs to draw it: `model.py` and `counts.py` say the same.
 * Nothing is checked here, because the script or the editor has done that. */
const Model = (() => {
  "use strict";
  const entry = (value) => (typeof value === "string" ? { name: value } : value || {});
  const none = (value) => value === null || value === undefined || value === "";
  /** A value with its source: [value, source]. Nobody knows it: the value is null. */
  const pair = (value) => { const [known, from] = Array.isArray(value) ? value : [value]; return [none(known) ? null : known, from ? String(from) : null]; };

  /** `source` is the short form of one drawing: the big one, or a smaller one inside. */
  function open(source, { parts, links, runs } = Runs.open(source)) {
    const groups = new Map();
    for (const [id, value] of Object.entries(source.groups || {})) groups.set(id, { id, name: String(entry(value).name || id), group: entry(value).in ?? null });
    // In the middle of an edit, an arrow can lead to a part that is gone.
    for (const [key, { start, end }] of links) if (!parts.has(start) || !parts.has(end)) links.delete(key);
    for (const part of parts.values()) {
      Object.assign(part, { name: String(part.name || part.id), kind: String(part.kind || ""), mark: part.is || "work", group: part.in ?? null, outside: Boolean(part.outside), facts: factsOf(part.facts), needs: part.needs ?? null });
    }
    for (const link of links.values()) Object.assign(link, { name: String(link.name || ""), answer: String(link.answer || ""), waits: link.waits !== false, facts: factsOf(link.facts), tags: [] });
    const drawing = { source, parts, links, groups, runs, show: String(source.show || ""), shape: source.shape || "wide", sizes: Number.isInteger(source.sizes) ? source.sizes : 1, places: placesOf(source, parts) };
    settle(drawing);
    for (const link of links.values()) link.words = say.list([link.name, ...link.tags].filter(Boolean));
    return follow(drawing);
  }
  const factsOf = (table) => Object.entries(table || {}).map(([name, value]) => { const [known, source] = pair(value); return { name, value: known === null ? null : String(known), source }; });
  const placesOf = ({ places }, parts) => new Map(Object.entries(places || {}).filter(([id]) => parts.has(id)));

  /* ---------- counts and shares ---------- */
  /** A number with its source, and how people read it. */
  const count = (value) => { const [number, source] = pair(value); return { number, source, words: number === null ? say("unknown") : say.grouped(number) }; };
  const percent = (value) => { const [share] = pair(value); return share === null ? say("unknown") : say("share_of", { n: Math.round(Number(`${Number.parseFloat(share).toFixed(9)}e1`)) / 10 }); };
  /** Where each number stands: on the box that it leads to, or on the arrow when several arrows come to one box. */
  function settle({ parts, links }) {
    const into = new Map([...parts.keys()].map((id) => [id, []]));
    for (const link of links.values()) into.get(link.end).push(link);
    for (const [id, all] of into) {
      const part = parts.get(id), counts = all.map((link) => (none(link.count) ? null : count(link.count))), whys = all.filter((link) => !none(link.why));
      part.tally = none(part.count) ? sum(counts) : count(part.count);
      if (all.length > 1) all.forEach((link, i) => { if (counts[i]) link.tags.push(counts[i].words); });
      part.reasons = whys.length ? new Map(whys.flatMap((link) => (Array.isArray(link.why) ? [] : Object.entries(link.why))).map(([why, n]) => [why, count(n)])) : null;
    }
    for (const link of links.values()) if (!none(link.share)) link.tags.push(percent(link.share));
  }
  function sum(counts) {
    if (!counts.length || counts.includes(null)) return null;
    if (counts.length === 1) return counts[0];
    return count(counts.some((one) => one.number === null) ? null : counts.reduce((all, one) => all + one.number, 0));
  }

  /* ---------- the main run ---------- */
  /** What the map shows of the runs: the numbers of the first one on its links, the answers that come
   *  back, how it ends without each of its parts, and the causes of a fault. */
  function follow(drawing) {
    const { links, runs, source } = drawing, main = runs.values().next().value, numbers = new Map(), answers = new Set();
    for (const step of main?.steps || []) if (step.link) numbers.set(step.link, [...(numbers.get(step.link) || []), step.number]);
    for (const link of links.values()) if (link.answer) answers.add(link.key);
    for (const run of runs.values()) for (const step of run.steps) if (step.back) answers.add(step.link);
    return Object.assign(drawing, { main, numbers, answers, fates: fates(main), causes: Causes.open(source) });
  }
  /** How the main run ends without each of its parts. The part that begins it has a mark only when the data says it. */
  function fates(run) {
    if (!run?.steps.some((step) => Object.keys(step.without).length)) return new Map();
    return new Map([...new Set(run.steps.flatMap((step) => step.needs))].map((id) => [id, Runs.walk(run, new Set([id]))]).filter(([, end]) => end.say !== null).map(([id, end]) => [id, end.result]));
  }

  /** One drawing of the data with what it shares with the others: its name, where the times are from, and how
   *  long the steps take that open a smaller run. `id` is null for the big one. */
  function of(data, id = null) {
    const place = [...Nest.open(data).values()].find((one) => one.id === id), [holder, part] = Object.entries(data.parts).find(([, one]) => id && one.inside === id) || [];
    return Object.assign(open(id ? data.inner[id] : data, place), { id, times: String(data.times || ""), title: String((id ? data.inner[id].title || entry(part).name || holder || id : data.title) || "Untitled") });
  }

  return { open, of };
})();
if (typeof module === "object") module.exports = Model;
