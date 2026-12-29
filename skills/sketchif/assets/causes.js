/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Causes, counts and shares on the page. `causes.py` says what the top of a tree does when some of
 * its causes happen, and this file says the same, so that people can try it. A test asks both.
 * Everything is read from the data as it was written. */
const Causes = (() => {
  "use strict";
  const YES = "yes", NO = "no", OPEN = "open";
  const about = (one) => (typeof one === "string" ? { name: one } : one || {});
  /** A value with its source: [value, source]. Nothing and "" mean that nobody knows it. */
  const pair = (value) => { const [known, from] = Array.isArray(value) ? value : [value]; return [known === "" ? undefined : known ?? undefined, from]; };

  function links(source) {
    return Object.entries(source.links || {}).map(([key, one]) => { const [start, end] = key.split(" #")[0].split(" > "); return { key, start, end, ...about(one) }; })
      .filter(({ start, end }) => start in source.parts && end in source.parts);  // while somebody edits, an end can be gone
  }

  /** The trees of causes: { needs: {id: ...}, causes: Map of id to its causes }. */
  function open(source) {
    const into = new Map(Object.keys(source.parts).map((id) => [id, []])), causes = new Map();
    for (const { start, end } of links(source)) if (!into.get(end).includes(start)) into.get(end).push(start);
    const needs = Object.fromEntries(Object.entries(source.parts).map(([id, one]) => [id, about(one).needs ?? null]).filter(([, need]) => need !== null));
    const waiting = Object.keys(needs);
    while (waiting.length) {
      const id = waiting.shift();
      if (!causes.has(id)) { causes.set(id, into.get(id)); waiting.push(...into.get(id)); }
    }
    return { needs, causes };
  }

  /** What is no cause of anything else, and so what the drawing asks about. */
  const tops = ({ causes }) => { const lower = new Set([...causes.values()].flat()); return [...causes.keys()].filter((id) => !lower.has(id)); };

  /** How many causes are enough, or null when nobody said it. */
  function enough({ needs, causes }, id) {
    const need = needs[id] ?? (causes.get(id).length === 1 ? "any" : null);
    return { all: causes.get(id).length, any: 1 }[need] ?? need;
  }

  /** What happens when the causes in `off` do: a Map of id to yes, no or open. It never guesses. */
  function follow(tree, off) {
    const found = new Map();
    const ask = (id) => {
      if (!found.has(id)) { found.set(id, NO); found.set(id, off.has(id) ? YES : answer(id)); }
      return found.get(id);
    };
    const answer = (id) => {
      const all = tree.causes.get(id).map(ask), least = enough(tree, id), maybe = all.filter((one) => one !== NO).length;
      if (least === null) return maybe ? OPEN : NO;
      return all.filter((one) => one === YES).length >= least ? YES : maybe >= least ? OPEN : NO;
    };
    [...tree.causes.keys()].forEach(ask);
    return found;
  }

  /** This part and everything that leads to it. */
  function below({ causes }, top) {
    const found = new Set(), waiting = [top];
    while (waiting.length) { const id = waiting.pop(); if (!found.has(id)) { found.add(id); waiting.push(...causes.get(id)); } }
    return found;
  }

  /** The sign under a box that needs causes: [kind, words], or null. */
  function sign({ needs, causes }, id) {
    const need = needs[id], many = causes.get(id)?.length;
    if (need === undefined) return null;
    if (need === "any" || need === 1) return ["any", ""];
    return need === "all" || need === many ? ["all", ""] : ["some", `${need}/${many}`];
  }
  /** The signs that are there, the same ones as in the legend of a file. */
  function signs(tree, say) {
    const order = ["all", "any", "some"], all = new Map(Object.keys(tree.needs).map((id) => [sign(tree, id).join(" "), sign(tree, id)]));
    return [...all.values()].sort((a, b) => order.indexOf(a[0]) - order.indexOf(b[0]) || (a[1] < b[1] ? -1 : 1))
      .map(([kind, words]) => { const [n, m] = words.split("/"); return [kind, words, say(`draw_needs_${kind}`, { n, m })]; });
  }

  /* ---------- counts and shares ---------- */
  const percent = (n, say) => say("share_of", { n: Math.round(Number(`${n.toFixed(9)}e1`)) / 10 });
  /** A number as a fact: what people read, its source, and how it is written in that source. */
  const count = (value, say) => { const [n, from] = pair(value); return n === undefined ? [] : [say.grouped(n), from, String(n)]; };
  const share = (value, say) => { const [n, from] = pair(value); return n === undefined ? [] : [percent(Number.parseFloat(n), say), from, `${Number(Number(n.toString().replace("%", "")).toPrecision(6))} %`]; };

  /** What the fields of a link say, for its facts. */
  function ofLink(source, key, say) {
    const one = about(source.links[key]), out = {};
    if (one.count !== undefined) out[say("count")] = count(one.count, say);
    for (const [why, n] of Object.entries(Array.isArray(one.why) ? {} : one.why || {})) out[why] = count(n, say);
    if (one.share !== undefined) out[say("share")] = share(one.share, say);
    return out;
  }
  /** The same for a part: how many come to it and why they left, and what it owns through others. */
  function ofPart(source, id, say) {
    const own = about(source.parts[id]), into = links(source).filter((link) => link.end === id), out = {};
    const counts = into.map((link) => link.count).filter((one) => one !== undefined);
    if (own.count !== undefined) out[say("count")] = count(own.count, say);
    else if (counts.length && counts.length === into.length) {
      const known = counts.map(pair);
      out[say("count")] = counts.length === 1 ? count(counts[0], say) : known.some(([n]) => n === undefined) ? [] : count(known.reduce((sum, [n]) => sum + n, 0), say);
    }
    for (const link of into) for (const [why, n] of Object.entries(Array.isArray(link.why) ? {} : link.why || {})) out[why] = count(n, say);
    for (const { id: other, share: n } of through(source, id)) out[say("through", { x: about(source.parts[other]).name || other })] = [percent(n, say)];
    return out;
  }

  /** What a part owns through others: its share of each one times what that one owns. Only when every
   *  share on the way is known, and nobody owns a part of its own owner. */
  function through(source, id) {
    const all = links(source).filter((link) => link.share !== undefined).map((link) => ({ ...link, part: Number.parseFloat(pair(link.share)[0]) }));
    const found = new Map();
    const walk = (at, part, way) => all.filter((link) => link.start === at).every((link) => {
      if (way.includes(link.end)) return false;
      const now = (part * link.part) / 100;
      if (at !== id) found.set(link.end, (found.get(link.end) || 0) + now);
      return walk(link.end, now, [...way, link.end]);
    });
    return walk(id, 100, [id]) ? [...found].filter(([, n]) => !Number.isNaN(n)).map(([one, n]) => ({ id: one, share: n })) : [];
  }

  return { YES, NO, OPEN, open, tops, follow, below, sign, signs, ofLink, ofPart, through, pair };
})();
if (typeof module === "object") module.exports = Causes;
