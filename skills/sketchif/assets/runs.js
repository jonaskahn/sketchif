/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What a run is, without any drawing: its steps, the ways it splits into, what happens when a part
 * is off, and which points move where. The script says the same about the steps in `runs.py`. */
const Runs = (() => {
  "use strict";
  const TIMES = Rules.times;
  const SHORTEST = 2, KINDS = ["together", "in turn"];

  const entry = (value) => (typeof value === "string" ? { name: value } : value || {});

  /** Milliseconds for "40 ms" or "2 days", or null when nobody knows. */
  function timeOf(text) {
    const found = /^(\d+(?:\.\d+)?)\s*(ms|s|min|h|day|week|month|year)s?$/.exec(String(text ?? "").trim());
    return found ? Number(found[1]) * TIMES[found[2]] : null;
  }

  /** How many words people have to read. Chinese and Japanese have no spaces, and about three signs take as long as a word. */
  const EAST = new RegExp(`[${Rules.breaks.east}]`, "g"), wordsIn = (text) => text.split(/\s+/).length + (text.match(EAST) || []).length / 3;

  /** A short text for a time in milliseconds. */
  function sayTime(ms) {
    const [unit, size] = Object.entries(TIMES).reverse().find(([, size]) => ms >= size) || ["ms", 1];
    const count = Number((ms / size).toFixed(ms / size < 10 ? 1 : 0));
    return say(`time_${unit}`, { n: count });
  }
  /** The other way: what people type, in the words of the page or as it stands in the data. It gives
   *  [number, unit], without a unit when they typed none, and null for what it can't read. */
  function typedTime(text) {
    const plain = (words) => words.normalize("NFKC").trim().toLowerCase(), typed = plain(text).replace(/[٠-٩]/g, (one) => one.charCodeAt(0) - 0x660).replace(/(\d)[,٫](\d)/, "$1.$2");
    const forms = Object.keys(TIMES).flatMap((unit) => [["", `{n} ${unit}`], ["", `{n} ${unit}s`], ...Object.entries(say.forms(`time_${unit}`))].map(([form, words]) => ({ unit, form, words: plain(words) })));
    const alone = forms.find((one) => one.words === typed);  // like the Arabic word for "two days"
    if (alone) return [alone.form === "two" ? "2" : "1", alone.unit];
    const [, n, word] = /^(\d+(?:\.\d+)?)\s*(.*?)\.?$/.exec(typed) || [];
    if (!n || !word) return n ? [n] : null;
    const found = forms.find((one) => one.words.replace("{n}", "").trim() === word);
    return found ? [n, found.unit] : null;
  }

  /** The steps as they stand in the data, in the order of the rows, with their number, and with
   *  the split and the way that they belong to. Ways that go together share their numbers. */
  function flat(steps) {
    const out = [];
    let number = 1, split = 0;
    for (const raw of steps) {
      const kind = KINDS.find((word) => word in raw);
      if (!kind) { out.push({ raw, number: `${number}`, split: null, way: 0, at: 0 }); number += 1; continue; }
      const ways = raw[kind].map((way) => [way].flat()), all = ways.flatMap((way, w) => way.map((one, at) => ({ raw: one, at, way: w, split, number: `${number + at}${String.fromCharCode(97 + w)}` })));
      if (kind === "together") all.sort((a, b) => a.at - b.at || a.way - b.way);
      out.push(...all);
      number += Math.max(...ways.map((way) => way.length)); split += 1;
    }
    return out;
  }

  /** The full form of the drawing that the page needs. */
  function open(data) {
    const parts = new Map(), links = new Map(), runs = new Map();
    for (const [id, value] of Object.entries(data.parts || {})) parts.set(id, { id, name: id, ...entry(value) });
    for (const [key, value] of Object.entries(data.links || {})) {
      const [start, end] = key.split(" #")[0].split(" > ");
      links.set(key, { key, start, end, name: "", ...entry(value) });
    }
    for (const [id, value] of Object.entries(data.runs || {})) {
      const steps = flat(value.steps).map(openStep);
      const splits = value.steps.filter((raw) => KINDS.some((word) => word in raw)).map((raw) => {
        const kind = KINDS.find((word) => word in raw);
        return { kind, wait: raw.wait || "all", ways: raw[kind].length };
      });
      runs.set(id, { id, name: id, ...value, steps, splits });
    }
    return { parts, links, runs };
  }

  function openStep({ raw, ...place }) {
    const found = /^(\S+) ([<>]) (\S+?)( #\S+)?$/.exec(raw.on);
    const step = { ...raw, ...place, ms: timeOf(raw.takes), without: raw.without || {} };
    if (!found) return { ...step, part: raw.on, needs: [raw.on] };
    const [, a, way, b, extra = ""] = found;
    return { ...step, link: `${a} > ${b}${extra}`, back: way === "<", needs: way === "<" ? [b, a] : [a, b] };
  }

  /** What people see at one time: a list of steps for each moment. With `single`, ways that go
   *  together are shown one after the other, so that people can read each of them. */
  function moments(run, single) {
    const out = [];
    let mark = null;
    const order = run.steps.map((step, i) => i);
    if (single) order.sort((a, b) => { const [x, y] = [run.steps[a], run.steps[b]]; return x.split !== null && x.split === y.split ? x.way - y.way || x.at - y.at : a - b; });
    for (const i of order) {
      const { split, at } = run.steps[i], now = split === null || single || run.splits[split].kind !== "together" ? null : `${split} ${at}`;
      if (now && now === mark) out.at(-1).push(i); else out.push([i]);
      mark = now;
    }
    return out;
  }

  /** When each step ends in real life, and if that is sure. Ways that go together count once. */
  const plus = (a, b) => ({ ms: a.ms + b.ms, sure: a.sure && b.sure }), NOTHING = { ms: 0, sure: true };
  const took = (step) => ({ ms: step.ms || 0, sure: step.ms !== null });
  function clock(run) {
    const out = [];
    let now = NOTHING, ways = new Map(), split = null;
    for (const step of run.steps) {
      if (step.split !== split) { now = plus(now, long(run.splits[split], ways)); split = step.split; ways = new Map(); }
      const way = run.splits[split]?.kind === "together" ? step.way : 0;
      ways.set(way, plus(ways.get(way) || NOTHING, took(step)));
      out.push(plus(now, ways.get(way)));
    }
    out.total = plus(now, long(run.splits[split], ways)).ms;
    return out;
  }
  function long(split, ways) {
    const all = [...ways.values()], sure = all.every((one) => one.sure);
    return { ms: split?.wait === "first" ? ways.get(fastest(ways)).ms : Math.max(0, ...all.map((one) => one.ms)), sure };
  }
  const fastest = (ways) => [...ways].sort(([a, x], [b, y]) => y.sure - x.sure || (x.sure ? x.ms - y.ms : 0) || a - b)[0]?.[0] ?? 0;
  /** How long each way of a split takes, step by step: the last end of each way is its time. */
  function ends(run, split) {
    const ways = new Map();
    return run.steps.map((step, i) => {
      if (step.split !== split) return null;
      ways.set(step.way, plus(ways.get(step.way) || NOTHING, took(step)));
      return { i, way: step.way, ...ways.get(step.way) };
    }).filter(Boolean);
  }
  /** The way that comes first: the fastest one that we know. Ways in `lost` can't win. */
  const ahead = (run, split, lost = new Set()) => fastest(new Map(ends(run, split).filter((one) => !lost.has(one.way)).map((one) => [one.way, one])));

  /** True for the first step of a run, or of each way when the run begins with several. */
  function begins(run, i) {
    const { split, way } = run.steps[i];
    return !i || (split === 0 && run.steps[0].split === 0 && run.steps.findIndex((one) => one.split === 0 && one.way === way) === i);
  }

  /** Steps that never happen, because the first way is there before they begin. */
  function late(run, lost) {
    const out = new Set();
    run.splits.forEach((race, n) => {
      if (race.wait !== "first") return;
      const all = ends(run, n), first = ahead(run, n, lost[n]), won = all.findLast((one) => one.way === first);
      all.forEach((one, k) => {
        const before = all.slice(0, k).findLast((two) => two.way === one.way);
        if (won?.sure && one.way !== first && before?.sure && before.ms >= won.ms) out.add(one.i);
      });
    });
    return out;
  }

  /** Follow a run while some parts are off. It says "not known" instead of guessing. `nest` knows more
   *  when parts hold drawings: `gone(i, id)` says if a part is missing at one step, and `inside`
   *  has what happened in the smaller run of a step. */
  function walk(run, off, nest = {}) {
    const walked = follow(run, nest.gone || ((i, id) => off.has(id)), nest.inside || new Map());
    return { ...walked, late: late(run, walked.lost) };
  }
  function follow(run, isGone, inside) {
    const skipped = new Map(), leftOut = new Set(), lost = run.splits.map(() => new Set());
    for (const [index, step] of run.steps.entries()) {
      const gone = lost[step.split], broken = step.needs.filter((id) => isGone(index, id)), [doer] = step.needs;
      const small = broken.length ? null : inside.get(index), failed = small && small.result !== "works differently";
      if (gone?.has(step.way)) { skipped.set(index, ""); continue; }
      if (!broken.length && !failed) continue;
      const needed = failed ? [doer] : broken;
      const race = run.splits[step.split], answers = needed.map((id) => /^(stop|go on)(?::\s*([\s\S]+))?$/.exec(step.without[id] ?? ""));
      // One way is enough, so a way that fails stops nothing while another one is left.
      if (race?.wait === "first" && answers.some((answer) => answer?.[1] !== "go on") && gone.size + 1 < race.ways) {
        gone.add(step.way);
        skipped.set(index, say("enough"));
        continue;
      }
      if (failed) {
        // The step is the smaller run. So it stops with it, unless somebody said how to go on without it.
        if (small.result === "not known") return { result: "not known", skipped, end: index, missing: small.missing, small, lost };
        if (answers[0]?.[1] !== "go on") return { result: "stops", skipped, end: index, say: small.say, small, lost };
        skipped.set(index, answers[0][2] || "");
        leftOut.add(doer);
        continue;
      }
      if (begins(run, index) && isGone(index, doer) && !(doer in step.without)) return { result: "stops", skipped, end: index, say: null, lost };
      if (isGone(index, doer) && leftOut.has(doer) && !(doer in step.without)) {
        skipped.set(index, "");
        continue;
      }
      const missing = broken.find((id) => !(id in step.without));
      if (missing) return { result: "not known", skipped, end: index, missing, lost };
      const stop = answers.find((answer) => answer[1] === "stop");
      if (stop) return { result: "stops", skipped, end: index, say: stop[2] || "", lost };
      skipped.set(index, answers[0][2] || "");
      broken.forEach((id) => leftOut.add(id));
    }
    const changed = [...inside].filter(([i, small]) => !skipped.has(i) && small.result === "works differently").map(([, small]) => small);
    return { result: skipped.size || changed.length ? "works differently" : "works", skipped, end: null, changed, lost };
  }

  /**
   * Seconds on the screen for each step. Fixed steps keep their time. With a total, the
   * other steps share the rest, and a step that is slow in real life stays longer.
   */
  function share(steps, total) {
    const reading = steps.map((step) => Math.max(SHORTEST, 1.5 + wordsIn(step.say) / 3));
    if (!total) return steps.map((step, i) => step.seconds || reading[i]);
    const loose = steps.map((step, i) => i).filter((i) => !steps[i].seconds);
    const fixed = steps.reduce((sum, step) => sum + (step.seconds || 0), 0);
    const spare = Math.max(0, total - fixed - loose.length * SHORTEST);
    const real = loose.reduce((sum, i) => sum + (steps[i].ms || 0), 0);
    const words = loose.reduce((sum, i) => sum + reading[i], 0);
    return steps.map((step, i) =>
      step.seconds || SHORTEST + spare * (real ? (step.ms || 0) / real : reading[i] / words));
  }
  /** How fast a run goes on the screen. Medium is the time that people need to read a step at ease. */
  const SPEEDS = Rules.speeds;
  /** The times of a run in another speed. Nobody has to read more than four and a half words in a second,
   *  and `need` is the time that the points of each moment ask for. Fastest is for a run that people know
   *  already, so there all of this gets shorter. */
  function hurry(seconds, steps, speed, need = []) {
    const times = SPEEDS[speed] || 1, tight = Math.min(1, SPEEDS.faster / times);
    if (times === 1) return seconds;
    return seconds.map((time, i) => (steps[i].seconds ? time : times < 1 ? time / times
      : Math.min(time, Math.max(time / times, tight * Math.max(1, 0.5 + wordsIn(steps[i].say) / 4.5, (need[i] || 0) * 0.45)))));
  }
  /** The steps of one moment as one step: it lasts as long as the longest of them. */
  const joined = (steps) => (steps.length === 1 ? steps[0] : {
    say: steps.map((step) => step.say).join(" "),
    seconds: Math.max(0, ...steps.map((step) => step.seconds || 0)) || undefined,
    ms: steps.every((step) => step.ms === null) ? null : Math.max(...steps.map((step) => step.ms || 0)),
  });

  /** Every part that can be reached by following the arrows one way. */
  function chain(links, id, way) {
    const found = new Set([id]), waiting = [id];
    const [from, to] = way === "out" ? ["start", "end"] : ["end", "start"];
    while (waiting.length) {
      const here = waiting.pop();
      for (const link of links.values()) {
        if (link[from] === here && !found.has(link[to])) { found.add(link[to]); waiting.push(link[to]); }
      }
    }
    return found;
  }

  /** The shortest way along the arrows, in any direction, or null when nothing joins the two. */
  function route(links, from, to) {
    const back = new Map([[from, null]]), waiting = [from];
    while (waiting.length && !back.has(to)) {
      const here = waiting.shift();
      for (const link of links.values()) {
        const next = link.start === here ? link.end : link.end === here ? link.start : null;
        if (next !== null && !back.has(next)) { back.set(next, { link: link.key, back: next === link.start, from: here, to: next }); waiting.push(next); }
      }
    }
    if (!back.has(to)) return null;
    const out = [];
    for (let at = to; at !== from; at = out[0].from) out.unshift(back.get(at));
    return out;
  }

  /**
   * Which points move, and where. The answer has a list of tracks for each moment. A track is one
   * point: `id` stays the same from moment to moment, and `out` is the point that it comes out of.
   * Its legs are the ways it goes: `go` along an arrow with something, `walk` to another part with
   * nothing in its hands, or `work` inside a part. No point ever jumps. It begins where it was, and
   * it ends inside a part (`in`), in another point (`join`), or when nobody needs it (`fade`).
   */
  function journey(run, links, walked, turns = moments(run)) {
    const { steps } = run, order = turns.flat(), nth = new Map(turns.flatMap((list, m) => list.map((i) => [i, m])));
    const live = (i) => !walked.late.has(i) && !walked.skipped.has(i) && i !== walked.end && (walked.end === null || nth.get(i) <= nth.get(walked.end));
    const doer = (i) => steps[i].needs[0], points = new Set();
    let count = 0, main = null, ways = new Map(), here = null, coming = new Set(), kept = [];

    /** What this point does next: the rest of its way, and then what comes after the split. */
    const later = (i) => order.slice(order.indexOf(i) + 1).filter((n) => live(n) && (steps[i].split === null || steps[n].split !== steps[i].split || steps[n].way === steps[i].way));
    const born = (at, out = null) => { const point = { id: count += 1, at, out, open: [], rests: false }; points.add(point); return point; };

    return turns.map((list) => {
      const tracks = new Map();
      const track = (point) => {
        if (!tracks.has(point.id)) tracks.set(point.id, { id: point.id, at: point.at, legs: [], ...(point.out && { out: point.out.id, after: tracks.get(point.out.id)?.legs.length || 0 }) });
        point.out = null;
        return tracks.get(point.id);
      };
      const leave = (point, end, into) => { Object.assign(track(point), { end }, into && { into: into.id }); points.delete(point); };
      const goes = (point, leg, i) => { track(point).legs.push({ kind: "go", ...leg, step: i }); point.at = leg.to; };
      const walks = (point, to, i) => {
        if (point.at === to) return;
        const way = route(links, point.at, to);
        track(point).legs.push(...(way && way.length < 5 ? way : [{ link: null, from: point.at, to }]).map((leg) => ({ kind: "walk", ...leg, step: i })));
        point.at = to;
      };
      points.forEach(track);

      for (const i of list.filter(live)) {
        const step = steps[i], { split, way } = step, from = doer(i), after = later(i), next = after.length ? doer(after[0]) : null;
        if (split !== here) {
          if (ways.size) {
            // All ways are there, or the first one is: from now on it is one point again.
            const race = run.splits[here].wait === "first", first = race ? ahead(run, here, walked.lost[here]) : [...ways.keys()][0];
            main = ways.get(first) || [...ways.values()][0];
            for (const point of ways.values()) if (point !== main) leave(point, race || point.at !== main.at ? "fade" : "join", main);
            main.open = kept;
          }
          ways = new Map(); here = split; kept = main?.open || [];
          coming = new Set(steps.filter((one, n) => split !== null && one.split === split && live(n)).map((one) => one.way));
        }
        let point = split === null ? main : ways.get(way);
        if (!point) {
          coming.delete(way);
          if (!main) point = born(from);
          else if (coming.size) point = born(main.at, main);
          else { point = main; point.open = []; main = null; }
        }
        // A message that waits at this part goes on from here.
        const resting = point.at !== from && [...points].find((one) => one.rests && one.at === from);
        if (resting) {
          if (point.open.length || after.some((n) => doer(n) === point.at)) point.rests = true; else leave(point, "fade");
          point = resting; point.rests = false;
        }
        if (split === null) main = point; else ways.set(way, point);
        walks(point, from, i);
        if (!step.link) { track(point).legs.push({ kind: "work", from, to: from, step: i }); continue; }

        const link = links.get(step.link), to = step.needs[1], leg = { link: step.link, back: step.back, from, to };
        if (step.back) {
          goes(point, leg, i);
          while (point.open.length && point.open.pop().link !== step.link);
        } else if (link.waits === false && (after.some((n) => doer(n) === from) || point.open.at(-1)?.to === from)) {
          // Nobody waits for this message, so it is a point of its own.
          const message = born(from, point);
          goes(message, leg, i);
          if (after.some((n) => doer(n) === to)) message.rests = true; else leave(message, "in");
        } else {
          const told = after.some((n) => steps[n].back && steps[n].link === step.link);
          goes(point, leg, i);
          if (link.waits !== false && (link.answer || told)) point.open.push({ ...leg, told });
        }
        // Before the next step begins somewhere else, the open answers come back, the newest first.
        while (point.open.length && point.at !== next) {
          const top = point.open.at(-1);
          if (top.told || top.to !== point.at) break;
          point.open.pop();
          goes(point, { link: top.link, back: true, from: top.to, to: top.from }, i);
        }
        // At the end of its way, a point goes to the place where the others come too, and waits.
        const late = steps.some((one, n) => one.split === split && one.way === way && walked.late.has(n));
        if (split !== null && next !== null && steps[after[0]].split !== split && !late) walks(point, next, i);
      }
      // Somebody else is first, so a slow way still works on its last step, until the others go on.
      const now = list.at(-1), own = (way) => steps.map((one, n) => n).filter((n) => steps[n].split === here && steps[n].way === way);
      const over = (way) => !own(way).some((n) => live(n) && nth.get(n) > nth.get(now));
      if (here !== null && steps[now].split === here) {
        for (const [way, point] of ways) {
          if (!over(way)) continue;
          if (own(way).some((n) => walked.late.has(n))) track(point).legs.push({ kind: "work", from: point.at, to: point.at, step: now });
          // `ready`: it stands where the others will come too. `more`: some of them still have steps to go.
          else Object.assign(track(point), { ready: true, more: coming.size > 0 || [...ways.keys()].some((one) => !over(one)) });
        }
      }
      return [...tracks.values()];
    });
  }
  return { TIMES, timeOf, sayTime, typedTime, wordsIn, flat, open, moments, clock, ahead, walk, share, SPEEDS, hurry, joined, chain, route, journey };
})();
if (typeof module === "object") module.exports = Runs;
