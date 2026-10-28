/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Where each moving point is at any time. A point follows the arrows, and at a box it follows the
 * edge of that box to the next arrow. So it never cuts through a box, and it never jumps. */
const Motion = (() => {
  "use strict";
  const NEAR = 3, FAST = 330;   // a gap that nobody sees, and how far a point goes along an edge in one second

  const far = (a, b) => Math.hypot(b.x - a.x, b.y - a.y);
  const angle = (a, b) => (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI;
  const mix = (a, b, s) => ({ x: a.x + (b.x - a.x) * s, y: a.y + (b.y - a.y) * s });
  const between = (long, least, most) => Math.min(most, Math.max(least, long));

  const ease = (t) => (t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2), back = (s) => (s < 0.5 ? Math.sqrt(s / 2) : 1 - Math.sqrt((1 - s) / 2));

  /** When a point has done its way along the edge, and takes its arrow or begins to work. */
  function leaves(blocks) {
    let sum = 0;
    for (const block of blocks) {
      const way = block.ways?.find((one) => one.leg && !one.empty);
      if (way) return sum + block.long * back(way.from / block.long);
      if (block.kind === "work") return sum;
      sum += block.long;
    }
    return sum;
  }

  /** A line through points, which can be asked for the place after any length. */
  function line(points) {
    const ends = [0];
    for (let i = 1; i < points.length; i += 1) ends.push(ends[i - 1] + far(points[i - 1], points[i]));
    const long = ends.at(-1);
    return { long, points, at(length) {
      const want = between(length, 0, long);
      let low = 0, high = ends.length - 1;
      while (high - low > 1) { const middle = (low + high) >> 1; if (ends[middle] <= want) low = middle; else high = middle; }
      const step = ends[high] - ends[low];
      return step ? mix(points[low], points[high], (want - ends[low]) / step) : { x: points[low].x, y: points[low].y };
    } };
  }

  /** The place on an edge that is nearest to a point. */
  const near = (edge, spot) => {
    let best = edge.points[0], least = Infinity;
    edge.points.forEach((one, i, all) => {
      const two = all[(i + 1) % all.length], long = far(one, two) || 1, s = between(((spot.x - one.x) * (two.x - one.x) + (spot.y - one.y) * (two.y - one.y)) / long ** 2, 0, 1), at = mix(one, two, s), now = far(at, spot);
      if (now < least) { best = at; least = now; }
    });
    return best;
  };

  /** The way along a closed edge from one place to another: the shorter one of the two. */
  function around(edge, from, to) {
    const all = edge.points, first = (spot) => all.reduce((best, one, i) => (far(one, spot) < far(all[best], spot) ? i : best), 0);
    const a = first(from), b = first(to), turn = (way) => {
      const out = [from];
      for (let i = a; ; i = (i + way + all.length) % all.length) { out.push(all[i]); if (i === b) break; }
      // The first and the last corner can lie behind the point. Then it doesn't go back to them.
      if (out.length > 2 && far(from, out[2]) < far(out[1], out[2])) out.splice(1, 1);
      if (out.length > 2 && far(to, out.at(-2)) < far(out.at(-1), out.at(-2))) out.pop();
      return line([...out, to]);
    };
    const [one, two] = [turn(1), turn(-1)];
    return one.long <= two.long ? one : two;
  }

  /**
   * The plan for a whole run in one view. `tracks` come from `Runs.journey`. `see` knows the
   * drawing: `road(leg)` is the line of an arrow, `join(part, from, to, leg)` is the way between two
   * arrows, `home(part, leg)` is a place at a part where no arrow is, and `share(step)` says how
   * much of the time a step needs next to the others that go at the same time.
   */
  function plan(tracks, see) {
    const places = new Map();
    return tracks.map((list) => {
      const done = new Map(), firsts = new Map();
      for (const track of list) {
        const blocks = [], stops = [];
        let now = places.get(track.id) || null, face = now?.face ?? 0, trip = null, go = -1, waited = false;
        const add = (block) => { trip = null; blocks.push({ ...block, face }); };
        /** Ways that follow each other are one move, so the point glides on from one to the next. */
        const move = (way, long, more) => {
          if (!trip) { trip = { kind: "trip", long: 0, ways: [] }; blocks.push(trip); }
          trip.ways.push({ way, from: trip.long, long, ...more }); trip.long += long;
          now = way.at(way.long);
          if (way.long > 1) face = angle(way.at(way.long - Math.min(9, way.long)), now);
        };
        const out = track.out && done.get(track.out);
        if (!now && out) {
          now = out.stops[track.after] || out.start; face = now?.face ?? out.face;
          // Until it leaves, it goes together with the point that it comes out of.
          const { count = 0, ways = 0 } = out.cuts[track.after] || {};
          blocks.push(...out.blocks.slice(0, count).map((block) => ({ ...block, rest: false, appear: false })));
          if (ways) {
            const half = blocks.pop().ways.slice(0, ways).map((one) => ({ ...one, leg: null, appear: false }));
            trip = { kind: "trip", ways: half, long: half.at(-1).from + half.at(-1).long }; blocks.push(trip);
          }
        }
        const born = !now, start = now;
        let first = born;
        const legs = track.legs, cuts = [], cut = () => { stops.push(now); cuts.push({ count: blocks.length, ways: trip?.ways.length || 0 }); };
        for (const [n, leg] of legs.entries()) {
          cut();
          const empty = leg.kind === "walk";
          if (leg.kind === "go") go += 1;
          if (leg.kind === "work") {
            if (!now) { now = see.home(leg.from, leg); if (!now) continue; }
            else { const spot = see.level?.(leg, now); if (spot && far(spot, now) > NEAR) move(line([now, spot]), between(far(now, spot) / FAST, 0.25, 0.9), { go, empty: true }); }
            add({ kind: "work", long: 0.9, at: now, go, appear: first }); first = false;
            continue;
          }
          const road = see.road(leg) || (empty && now && see.glide(leg, now));
          if (!road) continue;
          const begin = road.at(0);
          firsts.set(track.id, firsts.get(track.id) || begin);
          if (now && far(now, begin) > NEAR) {
            const way = see.join(leg.from, now, begin, leg);
            move(way, between(way.long / FAST, 0.2, 1), { go: Math.max(0, go - 1), before: go, empty });
          } else if (now && leg.back && !empty && legs[n - 1]?.kind === "go") {
            add({ kind: "wait", long: 0.4, at: now, go: Math.max(0, go - 1), rest: !waited }); waited = true;
          }
          move(road, empty ? between(road.long / FAST, 0.35, 1) : between(road.long / 200, 0.7, 1.7) * (leg.back ? 0.9 : 1), { go: Math.max(0, go), leg, empty, appear: first });
          first = false;
        }
        cut();
        done.set(track.id, { id: track.id, ready: track.ready, more: track.more, blocks, stops, face, cuts, start, end: now, last: Math.max(0, go), steps: legs.map((leg) => leg.step) });
        if (now) places.set(track.id, { ...now, face });
      }
      // A point that ends in another one goes to the place where that one leaves.
      for (const track of list) {
        const mine = done.get(track.id);
        if (track.end === "join" && mine.end) {
          const goal = firsts.get(track.into) || done.get(track.into)?.end;
          if (goal && far(goal, mine.end) > NEAR) {
            const way = see.join(track.at, mine.end, goal, { step: null }), long = between(way.long / FAST, 0.2, 1);
            mine.blocks.push({ kind: "trip", long, ways: [{ way, from: 0, long, go: 0 }] });
            mine.end = goal;
          }
          mine.gone = true; mine.into = done.get(track.into);
        } else if (track.end && mine.end) { mine.blocks.push({ kind: "gone", face: mine.face, long: 0.4, at: mine.end, go: mine.last }); mine.gone = true; }
        if (track.end) places.delete(track.id);
      }
      const need = (track) => track.blocks.reduce((sum, block) => sum + block.long, 0);
      // The points meet: who is there first waits until the last one comes, and then they are one.
      for (const main of new Set([...done.values()].map((track) => track.into).filter(Boolean))) {
        const others = [...done.values()].filter((track) => track.into === main), last = Math.max(...others.map(need)), first = leaves(main.blocks);
        if (last > first) main.blocks.unshift({ kind: "hold", long: last - first, at: main.start, face: main.blocks[0]?.face ?? main.face });
        for (const one of others) one.blocks.push({ kind: "hold", long: Math.max(0, first - need(one)) + 0.02, at: one.end, face: one.face });
      }
      for (const mine of done.values()) {
        mine.need = need(mine.into || mine);
        mine.share = Math.max(0, ...(mine.into || mine).steps.map(see.share));
      }
      const all = [...done.values()].filter((track) => track.end);
      return { tracks: all, need: Math.max(0, ...all.map((track) => track.need)) };
    });
  }

  /** One point `t` seconds after its moment began, or null when it isn't there. */
  function spot(track, t, total) {
    // Not enough time: everything goes faster. Time to spare: it waits where the work is done.
    // With a little time to spare it goes a little slower.
    const room = total * 0.94 * (track.share || 1), quick = Math.max(1 / 1.4, track.need / room), spare = Math.max(0, room * quick - track.need);
    const resting = track.blocks.find((one) => one.rest) || track.blocks.find((one) => one.kind === "work");
    let left = t * quick, now = null;
    for (const one of track.blocks) {
      const long = one.long + (one === resting ? spare : 0);
      if (left < long) { now = { one, way: left / long, worked: left }; break; }
      left -= long;
    }
    const still = { id: track.id, at: track.end, turn: track.face, clear: 1, ring: null, go: track.last, kind: "rest", empty: false, ready: track.ready, more: track.more };
    if (!now) return track.gone ? null : still;
    const { one, way, worked } = now;
    if (one.kind === "hold") return { ...still, at: one.at, turn: one.face };
    if (one.kind === "wait" || one.kind === "work") return { ...still, at: one.at, turn: one.face, go: Math.max(0, one.go), kind: one.kind, ring: (worked / 0.9) % 1, clear: one.appear ? Math.min(1, worked * 4) : 1 };
    if (one.kind === "gone") return { ...still, at: one.at, kind: "gone", clear: 1 - ease(way) };
    const at = ease(way) * one.long, part = one.ways.findLast((each) => at >= each.from) || one.ways[0], length = ((at - part.from) / part.long) * part.way.long;
    const place = part.way.at(length);
    // The nose looks a little ahead and behind, over the ends of a way too, so it turns and never flips.
    const look = (more) => {
      let n = one.ways.indexOf(part), want = length + more;
      while (want < 0 && n > 0) { n -= 1; want += one.ways[n].way.long; }
      while (want > one.ways[n].way.long && n < one.ways.length - 1) { want -= one.ways[n].way.long; n += 1; }
      return one.ways[n].way.at(want);
    };
    const [behind, ahead] = [look(-9), look(9)];
    return { ...still, at: place, turn: far(behind, ahead) > 0.5 ? angle(behind, ahead) : track.face, clear: part.appear ? Math.min(1, (at - part.from) * 5) : 1, go: part.go, kind: part.leg ? (part.leg.back ? "back" : "in") : "edge", leg: part.leg, empty: Boolean(part.empty) };
  }
  return { line, near, around, plan, spot };
})();
if (typeof module === "object") module.exports = Motion;
