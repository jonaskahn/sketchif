/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * One process from several runs, after somebody changed them in the page: its symbols, their places and the
 * way of every arrow. The twin of `flow.py` and `flow_place.py`, and `process.js` draws it. */
const Weave = (() => {
  "use strict";
  const { box } = Place, START = "start", END = "end", STEP = "step", ASK = "ask", ALL = "all", MEET = "meet";
  const put = (table, key, value) => { if (!table.has(key)) table.set(key, value); return table.get(key); }, plain = (words) => words.replace(/[.。]+$/, "");

  /* ---------- the symbols ---------- */

  /** What makes two steps the same one: the same place and the same words. */
  const keyOf = (step) => `${step.link || step.part}|${step.back ? 1 : 0}|${plain(step.say.toLowerCase().split(/\s+/).filter(Boolean).join(" "))}`;

  /** The symbols while the runs come in one by one. Two steps are the same one when they happen in the same
   *  place and say the same. A step of a way that goes at the same time as others is only the same as one of
   *  that very way, because there every way must come to its end. */
  class Web {
    constructor(process, drawing) { Object.assign(this, { process, drawing, nodes: new Map(), ids: new Map(), next: new Map(), arrows: [], asked: new Set(), open: [], forks: new Set() }); }
    keeps(id) { return this.drawing.parts.get(id).mark === "store"; }
    /** The part that does a step. A store only keeps things, so the other end does the work. */
    worker({ needs }) { return needs.length > 1 && this.keeps(needs[0]) && !this.keeps(needs[1]) ? needs[1] : needs[0]; }
    node(key, kind, part) {
      const name = JSON.stringify(key);
      if (!this.ids.has(name)) { const id = `${kind}${this.ids.size}`; this.ids.set(name, id); this.nodes.set(id, { id, kind, part, say: "", at: new Map(), main: false, store: null, inside: false }); }
      return this.nodes.get(this.ids.get(name));
    }
    join(before, after, run) { for (const one of before) { const runs = put(put(this.next, one.id, new Map()), after.id, []); if (!runs.includes(run.id)) runs.push(run.id); } }

    follow(run) {
      const [begin] = run.steps, first = [keyOf(begin), begin.split !== null], seen = [], start = (step) => this.node([START, first], START, this.worker(step));
      let last = [];
      for (const chunk of chunks(run)) {
        const split = chunk.length > 1 ? run.splits[chunk[0][1].split] : null;
        if (split?.kind === "together") { last = this.together(run, chunk, split, last.length ? last : [start(chunk[0][1])]); seen.push(last[0].id); continue; }
        for (const [index, step] of chunk) { last = [this.step(run, index, step, "", last.length ? last : [start(step)])]; seen.push(last[0].id); }
      }
      this.open.push([run, last, last.length === 1 && seen.filter((id) => id === last[0].id).length > 1]);
    }
    step(run, index, step, home, before) {
      const part = this.worker(step), node = this.node([STEP, home, keyOf(step)], STEP, part);
      node.say ||= step.say;
      node.store = step.needs.find((id) => id !== part && this.keeps(id)) ?? null;
      node.inside ||= Boolean(step.run || (step.part && this.drawing.parts.get(step.part).inside));
      put(node.at, run.id, []).push(index);
      this.join(before, node, run);
      return node;
    }
    /** Ways at the same time: a (+) where they begin, and one where all of them are there. */
    together(run, chunk, { wait }, before) {
      const ways = new Map();
      for (const [index, step] of chunk) put(ways, step.way, []).push([index, step]);
      const block = [wait, [...ways.values()].map((way) => keyOf(way[0][1]))], fork = this.node([ALL, block], ALL, before[0].part), ends = [];
      fork.say = wait === "first" ? say("draw_first") : "";
      this.forks.add(fork.id);
      this.join(before, fork, run);
      for (const way of ways.values()) { let last = [fork]; for (const [index, step] of way) last = [this.step(run, index, step, [block, keyOf(way[0][1])], last)]; ends.push(...last); }
      const meet = this.node([MEET, block], wait === "all" ? ALL : MEET, ends[0].part);
      this.join(ends, meet, run);
      return [meet];
    }

    /** What only the whole process knows: the ends, the questions and the main way. */
    finish() {
      const back = new Set(this.open.filter(([, , again]) => again).map(([run]) => run.id));
      for (const [run, last, again] of this.open) {
        // A run that ends with a step that it did before has come back. The others go on there.
        if (!(again && [...this.next.get(last[0].id)?.values() || []].flat().some((id) => !back.has(id)))) this.join(last, this.node([END, last[0].id], END, last[0].part), run);
      }
      for (const [id, after] of [...this.next]) {
        const here = this.nodes.get(id);
        if (here.kind === MEET) this.meet(here, after);
        else if (after.size > 1 && !this.forks.has(id)) { const ask = this.node([ASK, id], ASK, here.part); this.next.set(id, new Map([[ask.id, [...new Set([...after.values()].flat())]]])); this.next.set(ask.id, after); }
      }
      const order = this.process.runs;
      for (const [id, after] of this.next) for (const [goal, found] of after) { const runs = [...new Set(found)].sort((a, b) => order.indexOf(a) - order.indexOf(b)); this.arrows.push({ start: id, end: goal, runs, main: runs.includes(order[0]), name: "" }); }
      for (const arrow of this.arrows) if (arrow.main) for (const id of [arrow.start, arrow.end]) this.nodes.get(id).main = true;
      for (const node of this.nodes.values()) if (node.kind === ASK) this.ask(node);
      for (const node of this.nodes.values()) if (node.kind === ALL) { const after = new Set(this.arrows.filter((one) => one.start === node.id).map((one) => this.nodes.get(one.end).part)); if (after.size === 1) [node.part] = after; }
    }
    /** Where the first way is enough. Several steps after it: it's the place of the question. One step: the
     *  ways go straight there. Nothing: each way has an end of its own. */
    meet(here, after) {
      if (after.size > 1) { here.kind = ASK; return; }
      const [goal] = after.keys(), over = this.nodes.get(goal).kind === END;
      for (const [id, found] of [...this.next]) {
        if (!found.has(here.id)) continue;
        const own = over ? this.node([END, id], END, this.nodes.get(id).part).id : goal, runs = found.get(here.id);
        found.delete(here.id);
        found.set(own, [...runs, ...found.get(own) || []]);
      }
      if (over) this.nodes.delete(goal);
      this.next.delete(here.id); this.nodes.delete(here.id);
    }
    /** The question of a (X), who asks it, and the names of its ways. */
    ask(node) {
      const { asks } = this.process, { runs } = this.drawing, ways = this.arrows.filter((one) => one.start === node.id), before = this.arrows.filter((one) => one.end === node.id).map((one) => this.nodes.get(one.start));
      const ends = before.flatMap((one) => [...one.at].flatMap(([run, at]) => at.map((n) => runs.get(run).steps[n].needs.at(-1)))), doers = new Set(ways.map((one) => this.nodes.get(one.end).part));
      let homes = [...new Set([...(doers.size === 1 ? doers : []), ...ends, node.part])].filter((id) => !this.keeps(id));
      if (!homes.length) homes = [node.part];
      const about = (key) => key.replace(/ #\d+$/, ""), key = homes.flatMap((id) => Object.keys(asks).filter((one) => about(one) === id && !this.asked.has(one)))[0], ask = asks[key] || { say: "", ways: {} };
      node.part = key === undefined ? homes[0] : about(key);
      if (key !== undefined) this.asked.add(key);
      node.say = ask.say;
      for (const arrow of ways) arrow.name = ask.ways[arrow.runs.find((run) => run in ask.ways)] ?? runs.get(arrow.runs[0]).name;
    }
  }
  /** The steps one by one, and all steps of a split together. */
  function chunks({ steps }) {
    const out = [];
    steps.forEach((step, index) => { if (index && step.split !== null && step.split === steps[index - 1].split) out.at(-1).push([index, step]); else out.push([[index, step]]); });
    return out;
  }
  /** One entry of "processes" in its full form. */
  function read({ name, runs, asks }, id) {
    const full = (one) => (typeof one === "string" ? { say: one, ways: {} } : { say: String(one.say || ""), ways: Object.fromEntries(Object.entries(one.ways || {}).map(([run, word]) => [run, String(word)])) });
    return { id, name: String(name || id), runs, asks: Object.fromEntries(Object.entries(asks || {}).map(([key, one]) => [key, full(one)])) };
  }

  /* ---------- places ---------- */

  const TASK_TEXT = 13, TASK_LINE = 17, WHO = 11.5, WHO_LINE = 16, SIGN_ROOM = 36, TASK_PAD = 11, TASK_LINES = 4, TASK_WIDTHS = [156, 168, 180, 192, 204, 216, 240], DIAMOND = 25, ROUND = 16;
  const WORD = 12.5, WORD_LINE = 15.5, WORD_ROOM = 96, ASK_ROOM = 128, STORE_W = 38, STORE_H = 30, STORE_GAP = 20, HEAD_TEXT = 14, HEAD_LINE = 19, HEAD_ROOM = 124, GAP = 46, LANE_PAD = 22, NEAR = 23, TRACK = 14, POOL_GAP = 26;
  const ASIDE = { [ALL]: 14, [ASK]: 22 }, SIDE = 14, BEND = 60, CROSS = 50, OFF = 3, BESIDE = 25, BACKWARDS = 1.5, RIGHT = 0, LEFT = 1, DOWN = 2, UP = 3, MOVES = [[1, 0], [-1, 0], [0, 1], [0, -1]], SEARCHED = 7;
  const widest = (lines) => Math.max(...lines.map((line) => Text.width(line, WORD))), twice = (a, b) => `${a}\n${b}`;

  /** The finished process: its symbols in their places, the lanes, and a way for each arrow. */
  function open(drawing, id) {
    const process = read(drawing.source.processes[id], id), web = new Web(process, drawing);
    for (const run of process.runs) web.follow(drawing.runs.get(run));
    web.finish();
    const flow = { nodes: web.nodes, arrows: web.arrows, process }, [what, homes, lanes] = lanesOf(flow, drawing), laneOf = new Map([...flow.nodes].map(([node, one]) => [node, homes.get(one.part)])), [back, column] = columns(flow);
    const row = rows(flow, lanes, laneOf, column, back), first = (n) => lanes.slice(0, n).reduce((sum, lane) => sum + lane.rows, 0), exits = exitsOf(flow, row, first, laneOf, back), spots = spotsOf(flow, drawing, lanes, laneOf, exits);
    for (const [node, spot] of spots) { spot.column = column.get(node); spot.row = first(laneOf.get(node)) + row.get(node); }
    const head = Math.max(...lanes.map((lane) => Math.min(HEAD_ROOM, Text.width(lane.name, HEAD_TEXT)))) + 2 * SIDE, sheet = new Board(flow, spots, lanes, exits, back).finish(Math.max(84, Place.round(head)));
    Object.assign(sheet, { what, laneOf, words: [] });
    nameWays(sheet, exits);
    return sheet;
  }

  /** What makes a lane, the lane of each part, and the lanes from top to bottom. A part that somebody else
   *  controls has a pool of its own. Ours are one pool. */
  function lanesOf(flow, drawing) {
    const doers = [...new Set([...flow.nodes.values()].map((node) => node.part))], ours = doers.filter((id) => !drawing.parts.get(id).outside), [what, mine] = ours.length ? Lanes.lanesFor(drawing, ours) : ["part", new Map()];
    const names = new Map(doers.map((id) => [id, mine.has(id) ? `+${mine.get(id)}` : `-${id}`])), own = (one) => one[0] === "+", order = [...new Set(names.values())], first = Math.max(0, order.findIndex(own)), hops = new Map();
    for (const arrow of flow.arrows) { const [a, b] = [arrow.start, arrow.end].map((id) => names.get(flow.nodes.get(id).part)); if (a !== b) hops.set(twice(a, b), (hops.get(twice(a, b)) || 0) + (arrow.main ? 3 : 2)); }
    const top = order.slice(0, first), middle = order.filter(own), low = order.filter((one) => !own(one) && !top.includes(one)), all = [...top, ...calmest(top, middle, low, hops), ...low];
    const lanes = all.map((one, n) => ({ name: own(one) ? one.slice(1) : drawing.parts.get(one.slice(1)).name, pool: own(one) ? top.length : n < top.length ? n : n - middle.length + 1, rows: 1, y: 0, h: 0 }));
    return [what, new Map([...names].map(([id, name]) => [id, all.indexOf(name)])), lanes];
  }
  /** The order of our lanes with the shortest ways between them. The one that begins stays first. */
  function calmest(top, own, low, hops) {
    if (own.length < 3 || own.length > SEARCHED) return own;
    const ways = [...hops].map(([pair, times]) => [...pair.split("\n"), times]);
    let best = null, least = Infinity;
    const cost = (order) => {
      const at = new Map([...top, ...order, ...low].map((one, n) => [one, n])), far = ways.reduce((sum, [a, b, times]) => sum + times * (Math.abs(at.get(a) - at.get(b)) - 1), 0);
      return far + 0.01 * order.reduce((sum, one, n) => sum + Math.abs(n - own.indexOf(one)), 0);
    };
    const visit = (order, left) => {
      if (!left.length) { const now = cost(order); if (now < least) { least = now; best = order; } return; }
      left.forEach((one, i) => visit([...order, one], [...left.slice(0, i), ...left.slice(i + 1)]));
    };
    visit([own[0]], own.slice(1));
    return best;
  }

  /** The arrows that go back in time, and the column of each symbol: one after the last one that leads to it. */
  function columns({ nodes, arrows }) {
    const after = new Map([...nodes.keys()].map((id) => [id, []])), back = new Set(), done = new Set(), order = [], way = [];
    for (const arrow of [...arrows].sort((a, b) => b.main - a.main)) after.get(arrow.start).push(arrow.end);
    const visit = (id) => {
      way.push(id);
      for (const goal of after.get(id)) if (way.includes(goal)) back.add(twice(id, goal)); else if (!done.has(goal)) visit(goal);
      way.pop(); done.add(id); order.push(id);
    };
    for (const [id, node] of nodes) if (node.kind === START) visit(id);
    const column = new Map([...nodes.keys()].map((id) => [id, 0]));
    for (const id of order.reverse()) for (const goal of after.get(id)) if (!back.has(twice(id, goal))) column.set(goal, Math.max(column.get(goal), column.get(id) + 1));
    return [back, column];
  }

  /** The row of each symbol in its lane. The main way comes first and stays in the middle. */
  function rows({ nodes, arrows }, lanes, laneOf, column, back) {
    const taken = new Set(), row = new Map(), before = new Map(), after = new Map();
    for (const { start, end } of arrows) { if (!back.has(twice(start, end))) put(before, end, []).push(start); put(after, start, []).push(end); }
    // -1 when the way from here goes on to a lane above, 1 for one below, and 0 when it stays.
    const sideOf = (from) => { const here = laneOf.get(from), seen = new Set(); let id = from; while (!seen.has(id) && after.has(id)) { seen.add(id); [id] = after.get(id); if (laneOf.get(id) !== here) return laneOf.get(id) < here ? -1 : 1; } return 0; };
    const side = new Map([...nodes.keys()].map((id) => [id, sideOf(id)])), order = [...nodes.values()].sort((a, b) => b.main - a.main || column.get(a.id) - column.get(b.id) || !side.get(a.id) - !side.get(b.id) || (a.id < b.id ? -1 : 1));
    for (const node of order) {
      const lane = laneOf.get(node.id), here = column.get(node.id), known = (before.get(node.id) || []).filter((id) => row.has(id)).sort((a, b) => column.get(b) - column.get(a)), tries = [...known.filter((id) => laneOf.get(id) === lane).map((id) => row.get(id)), 0];
      for (let far = 1; far <= nodes.size; far += 1) tries.push(...(side.get(node.id) < 0 ? [-far, far] : [far, -far]));
      let mine, room;
      for (mine of tries) {
        let first = here;
        if (known.length) {
          const [one] = known, turns = [ASK, ALL].includes(nodes.get(one).kind), straight = laneOf.get(one) === lane && row.get(one) === mine;
          first = Math.min(here, column.get(one) + (turns && !straight ? 0 : 1));  // from a diamond the arrow goes straight down or up before it goes on
        }
        room = Array.from({ length: here - first + 1 }, (_, i) => `${lane} ${first + i} ${mine}`);
        if (!room.some((one) => taken.has(one))) break;
      }
      row.set(node.id, mine);
      for (const one of room) taken.add(one);
    }
    lanes.forEach((lane, n) => {
      const ids = [...row.keys()].filter((id) => laneOf.get(id) === n), mine = ids.map((id) => row.get(id)), low = Math.min(...mine);
      lane.rows = Math.max(...mine) - low + 1;
      for (const id of ids) row.set(id, row.get(id) - low);
    });
    return row;
  }

  /** The corner where each arrow leaves a symbol: a Map from its place in `arrows` to [side, how far aside]. Only a
   *  diamond has a choice. */
  function exitsOf({ nodes, arrows }, row, first, laneOf, back) {
    const found = new Map(), level = (id) => first(laneOf.get(id)) + row.get(id);
    for (const [id, node] of nodes) {
      const ways = arrows.map((_, n) => n).filter((n) => arrows[n].start === id);
      if (![ASK, ALL].includes(node.kind) || ways.length < 2) { for (const n of ways) found.set(n, [RIGHT, 0]); continue; }
      const far = new Map(ways.map((n) => [n, level(arrows[n].end) - level(id) || (back.has(twice(id, arrows[n].end)) ? -0.5 : 0)]));
      ways.sort((a, b) => far.get(a) - far.get(b) || arrows[a].main - arrows[b].main);
      const straight = ways.some((n) => !far.get(n));
      for (const [n, side] of [[ways[0], UP], [ways.at(-1), DOWN]]) {
        const right = far.get(n) * (side === DOWN ? 1 : -1) <= 0;
        if (!right && (straight || ways.length - ways.filter((one) => found.has(one)).length > 1)) found.set(n, [side, 0]);
      }
      const rest = ways.filter((n) => !found.has(n));
      let middle = rest.findIndex((n) => !far.get(n));
      if (middle < 0) middle = Math.max(0, rest.findIndex((n) => arrows[n].main));
      rest.forEach((n, k) => found.set(n, [RIGHT, (k - middle) * ASIDE[node.kind]]));
    }
    return found;
  }

  /** Every symbol with its words, still without a place. `reach` says how far everything that belongs to it goes from
   *  its middle: left, right, up and down. */
  function spotsOf(flow, drawing, lanes, laneOf, exits) {
    const spots = new Map(), lane = (id) => lanes[laneOf.get(id)].name, size = taskSize([...flow.nodes.values()].filter((node) => node.kind === STEP), drawing, lane);
    const spot = (w, h, more) => ({ box: box(0, 0, w, h), reach: [w / 2, w / 2, h / 2, h / 2], lines: [], who: [], store: null, beside: [0], above: [0], ...more });
    for (const [id, node] of flow.nodes) {
      const coming = flow.arrows.filter((arrow) => arrow.end === id).length;
      if (node.kind === STEP) {
        const [wide, high] = size, [lines, who] = taskWords(node, drawing, lane(id), wide), one = spot(wide, high, { lines, who });
        if (node.store) { one.store = box(SIGN_ROOM, high + STORE_GAP, STORE_W, STORE_H); one.reach[3] += STORE_GAP + STORE_H + 4; }
        if (coming > 1) { one.beside = [-16, 0, 16]; one.above = [-28, 0, 28]; }
        spots.set(id, one);
      } else spots.set(id, [ASK, ALL].includes(node.kind) ? diamond(node, usedOf(flow, exits, id), coming, spot) : spot(2 * ROUND, 2 * ROUND));
    }
    for (const kind of [START, END]) {
      const same = [...flow.nodes.values()].filter((node) => node.kind === kind).map((node) => node.id), named = new Map();
      if (same.length > 1) for (const arrow of flow.arrows) { const id = kind === START ? arrow.start : arrow.end; if (same.includes(id)) named.set(id, Text.wrap(drawing.runs.get(arrow.runs[0]).name, WORD, WORD_ROOM)); }
      for (const [id, words] of named) {
        const one = spots.get(id), half = widest(words) / 2;
        one.reach[0] = Math.max(one.reach[0], half); one.reach[1] = Math.max(one.reach[1], half); one.reach[3] += WORD_LINE * words.length + 6;
        one.lines = words;
      }
    }
    return spots;
  }
  /** The arrows that leave a symbol, by their corner. */
  const usedOf = ({ arrows }, exits, id) => new Map(arrows.map((arrow, n) => [n, arrow]).filter(([, arrow]) => arrow.start === id).map(([n, arrow]) => [exits.get(n).join(" "), { side: exits.get(n)[0], away: exits.get(n)[1], n, arrow }]));
  /** The words of a step, and who does it when the lane doesn't say it. */
  function taskWords(node, drawing, lane, wide) {
    const room = wide - SIGN_ROOM - TASK_PAD, who = drawing.parts.get(node.part).name;
    return [Text.wrap(plain(node.say), TASK_TEXT, room), who === lane ? [] : Text.wrap(who, WHO, room)];
  }
  /** One size for all steps, because equal boxes are calm. They get wider before they get high. */
  function taskSize(steps, drawing, lane) {
    let wide, words;
    for (wide of TASK_WIDTHS) { words = steps.map((node) => taskWords(node, drawing, lane(node.id), wide)); if (words.every(([lines, who]) => lines.length <= TASK_LINES && who.length < 2)) break; }
    return [wide, 2 * Math.ceil(Math.max(64, 2 * TASK_PAD + Math.max(...words.map(([lines, who], i) => lines.length * TASK_LINE + who.length * WHO_LINE + (steps[i].inside ? 12 : 0))) + 2) / 2)];
  }
  /** A diamond is as big as its ways need. Its question stands where no way goes. */
  function diamond(node, used, coming, spot) {
    const aside = [...used.values()].map((one) => Math.abs(one.away)), down = used.has(`${DOWN} 0`), top = used.has(`${UP} 0`);
    let free = 2 - top - down;
    free -= node.say && free ? 1 : 0;
    const more = Math.floor(Math.max(0, coming - free) / 2), beside = Array.from({ length: 2 * more + 1 }, (_, k) => (k - more) * ASIDE[ALL]);
    const half = Math.max(DIAMOND, Math.max(...aside, beside.at(-1)) + ASIDE[node.kind]), lines = node.say ? Text.wrap(node.say, WORD, ASK_ROOM) : [], above = over(half, used), one = spot(2 * half, 2 * half, { lines, beside }), { reach } = one;
    if (lines.length) {
      const wide = widest(lines), high = WORD_LINE * lines.length;
      if (!top || !down) { reach[top ? 3 : 2] = (top ? half + 7 : above) + high + 1; reach[0] = reach[1] = Math.max(half, wide / 2); } else { reach[2] = half - 4 + high + 1; reach[0] = Math.max(half, wide + 10); }
    }
    for (const { side, away, arrow } of used.values()) {
      if (!arrow.name) continue;
      const words = wayWords(arrow.name, aside.some(Boolean)), high = WORD_LINE * words.length;
      reach[1] = Math.max(reach[1], (side === RIGHT ? half : 0) + widest(words) + 14);
      if (side === DOWN) reach[3] = Math.max(reach[3], half + high + 8);
      else if (side === UP) reach[2] = Math.max(reach[2], above + high + 3);
      else if (!away) reach[2] = Math.max(reach[2], high + 10);
    }
    return one;
  }
  /** How far above the middle of a diamond words can begin, so that they stay clear of the name of the way that goes straight on. */
  function over(half, used) {
    const name = used.get(`${RIGHT} 0`)?.arrow.name || "", tight = [...used.values()].some((one) => one.away);
    return Math.max(half + 6, name ? WORD_LINE * wayWords(name, tight).length + 7 : 0);
  }
  /** The name of a way in lines. Ways that are close together have one line each. */
  const wayWords = (name, tight) => (tight ? [name] : Text.wrap(name, WORD, WORD_ROOM));

  /* ---------- the ways ---------- */

  /** The gaps and the middles of columns and rows as lines, and the ways that arrows take on them. `xs` and `ys` are
   *  lists of [kind, column or row, number]: "in" goes through symbols and "gap" between them. `flat` and `upright` say
   *  which points a line already uses, so no two arrows share a piece or a corner. They may only cross. */
  class Board {
    constructor(flow, spots, lanes, exits, back) {
      Object.assign(this, { flow, spots, lanes, exits, back });
      this.taken = new Set([...exits].map(([n, [side, away]]) => `${flow.arrows[n].start} ${side} ${away}`));
      this.cells = new Map([...spots].map(([id, spot]) => [`${spot.column} ${spot.row}`, id]));
      this.columns = 1 + Math.max(...[...spots.values()].map((spot) => spot.column));
      this.starts = lanes.map((_, n) => lanes.slice(0, n).reduce((sum, lane) => sum + lane.rows, 0));
      this.rows = lanes.reduce((sum, lane) => sum + lane.rows, 0);
      // An empty row still has the height of a line of text, and every place is a whole number.
      const far = (side, name, count) => Array.from({ length: count }, (_, n) => Math.ceil(Math.max(16, ...[...spots.values()].filter((spot) => spot[name] === n).map((spot) => spot.reach[side]))));
      [this.left, this.right] = [0, 1].map((side) => far(side, "column", this.columns)); [this.up, this.down] = [2, 3].map((side) => far(side, "row", this.rows));
    }
    /** Route with more and more lines in the gaps, until every arrow has a way. */
    finish(head) {
      let ways;
      for (const tracks of [3, 5, 9]) { this.lines(tracks); ways = this.routeAll(); if (ways.size === this.flow.arrows.length) break; }
      return this.sheet(ways, head);
    }

    lines(tracks) {
      const wide = new Map(), high = new Map(), sorted = (set) => [...set || [0]].sort((a, b) => a - b), gaps = (kind, n) => Array.from({ length: tracks }, (_, k) => [kind, n, k]);
      for (const spot of this.spots.values()) { for (const k of spot.above) put(wide, spot.column, new Set([0])).add(k); for (const k of spot.beside) put(high, spot.row, new Set([0])).add(k); }
      for (const [n, [, away]] of this.exits) high.get(this.spots.get(this.flow.arrows[n].start).row).add(away);
      this.xs = gaps("gap", -1); this.ys = [];
      for (let column = 0; column < this.columns; column += 1) this.xs.push(...sorted(wide.get(column)).map((k) => ["in", column, k]), ...gaps("gap", column));
      this.lanes.forEach((lane, n) => {
        this.ys.push(...gaps("top", n));
        for (let row = this.starts[n]; row < this.starts[n] + lane.rows; row += 1) this.ys.push(...sorted(high.get(row)).map((k) => ["in", row, k]), ...gaps("gap", row));
      });
      this.middle = Math.floor(tracks / 2);
      this.xAt = new Map(this.xs.map((line, i) => [line.join(" "), i])); this.yAt = new Map(this.ys.map((line, i) => [line.join(" "), i]));
      const { px, py } = this.measure(this.xs.filter(([kind]) => kind === "gap"), this.ys.filter(([kind]) => kind !== "in"), 0);
      this.px = this.xs.map((line) => px.get(line.join(" "))); this.py = this.ys.map((line) => py.get(line.join(" ")));
      this.owner = this.ys.flatMap((b) => this.xs.map((a) => (a[0] === "in" && b[0] === "in" ? this.cells.get(`${a[1]} ${b[1]}`) ?? null : null)));
    }
    /** Where each line is, when only the lines in `across` and `down` are there. */
    measure(across, down, head) {
      const px = new Map(), py = new Map(), lanes = [], of = (all, kind, n) => all.filter((line) => line[0] === kind && line[1] === n).sort((a, b) => a[2] - b[2]), set = (table, line, at) => table.set(line.join(" "), at);
      let x = head, y = 0;
      for (let column = -1; column < this.columns; column += 1) {
        const mine = of(across, "gap", column), least = column === -1 || column === this.columns - 1 ? LANE_PAD : GAP;
        if (column >= 0) { x += this.left[column]; for (const line of of(this.xs, "in", column)) set(px, line, x + line[2]); x += this.right[column]; }
        const wide = Math.max(mine.length ? 2 * NEAR + TRACK * (mine.length - 1) : least, least), start = x + (wide - TRACK * (mine.length - 1)) / 2;
        mine.forEach((line, n) => set(px, line, start + TRACK * n));
        x += wide;
      }
      this.lanes.forEach((lane, n) => {
        y += n && lane.pool !== this.lanes[n - 1].pool ? POOL_GAP : 0;
        const top = y, first = of(down, "top", n);
        first.forEach((line, k) => set(py, line, top + SIDE + TRACK * k));
        y += Math.max(LANE_PAD, first.length ? SIDE + TRACK * (first.length - 1) + NEAR : 0);
        for (let row = this.starts[n]; row < this.starts[n] + lane.rows; row += 1) {
          y += this.up[row];
          for (const line of of(this.ys, "in", row)) set(py, line, y + line[2]);
          y += this.down[row];
          const mine = of(down, "gap", row), from = y;
          mine.forEach((line, k) => set(py, line, from + NEAR + TRACK * k));
          y += Math.max(LANE_PAD, mine.length ? NEAR + TRACK * (mine.length - 1) + (row === this.starts[n] + lane.rows - 1 ? SIDE : NEAR) : 0);
        }
        lanes.push([top, y - top]);
      });
      return { px, py, wide: x, high: y, lanes };
    }

    routeAll() {
      const { arrows } = this.flow, size = this.xs.length * this.ys.length, ways = new Map(), back = (n) => this.goesBack(arrows[n]), far = (n) => { const a = this.spots.get(arrows[n].start), b = this.spots.get(arrows[n].end); return Math.abs(a.column - b.column) + Math.abs(a.row - b.row); };
      const order = arrows.map((_, n) => n).sort((a, b) => back(a) - back(b) || arrows[b].main - arrows[a].main || far(a) - far(b) || a - b);
      this.flat = new Uint8Array(size); this.upright = new Uint8Array(size); this.ports = new Set();
      const go = (n) => { const found = this.route(n); if (found) { ways.set(n, found); this.mark(found, 1); this.ports.add(found.out).add(found.into); } };
      order.forEach(go);
      for (const n of [...order, ...order]) {  // now everybody knows where the others go
        const way = ways.get(n);
        if (way) { this.mark(way, 0); this.ports.delete(way.out); this.ports.delete(way.into); ways.delete(n); }
        go(n);
      }
      return ways;
    }
    goesBack(arrow) { return this.back.has(twice(arrow.start, arrow.end)); }
    /** The middle of a symbol stays free, because its ports say who comes in and goes out. */
    mark({ points }, value) {
      const wide = this.xs.length, ends = [points[0], points.at(-1)].map(([x, y]) => y * wide + x);
      for (let i = 1; i < points.length; i += 1) {
        const [a, b] = [points[i - 1], points[i]], line = a[1] === b[1] ? this.flat : this.upright;
        for (let x = Math.min(a[0], b[0]); x <= Math.max(a[0], b[0]); x += 1) for (let y = Math.min(a[1], b[1]); y <= Math.max(a[1], b[1]); y += 1) if (!ends.includes(y * wide + x)) line[y * wide + x] = value;
      }
    }
    poolOf(id) { const { row } = this.spots.get(id); return this.lanes.find((lane, n) => row < this.starts[n] + lane.rows).pool; }
    /** Where an arrow may begin: [x, y, direction, port]. */
    doors(n) {
      const arrow = this.flow.arrows[n], spot = this.spots.get(arrow.start), ports = [this.exits.get(n)];
      if (this.flow.nodes.get(arrow.start).kind === STEP && (this.goesBack(arrow) || this.poolOf(arrow.start) !== this.poolOf(arrow.end))) ports.push([DOWN, 0], [UP, 0]);
      return ports.map(([way, away]) => [way, away, `${arrow.start} ${way} ${away}`]).filter(([way, , port]) => !this.ports.has(port) && !(way === DOWN && spot.store))
        .map(([way, away, port]) => [this.xAt.get(`in ${spot.column} 0`), this.yAt.get(`in ${spot.row} ${away}`), way, port]);
    }
    /** The port where an arrow comes in here, or null when there is none or it's taken. */
    doorIn(id, x, y, way) {
      const node = this.flow.nodes.get(id), spot = this.spots.get(id), side = { [RIGHT]: LEFT, [DOWN]: UP, [UP]: DOWN }[way], away = way === RIGHT ? this.ys[y][2] : this.xs[x][2], port = `${id} ${side} ${away}`, words = spot.lines.length && node.kind !== STEP;
      if (side === undefined || this.ports.has(port) || this.taken.has(port) || !(way === RIGHT ? spot.beside : spot.above).includes(away)) return null;
      if (side === DOWN && (spot.store || (words && spot.reach[3] > spot.box.h / 2))) return null;
      return side === UP && words && spot.reach[2] > spot.box.h / 2 ? null : port;
    }

    /** The calmest way: short, few corners, few crossings. Returns its points and both ports. */
    route(n) {
      const { start, end } = this.flow.arrows[n], wide = this.xs.length, tall = this.ys.length, goal = this.spots.get(end), back = this.goesBack(this.flow.arrows[n]), { px, py, owner } = this;
      const gx = px[this.xAt.get(`in ${goal.column} 0`)], gy = py[this.yAt.get(`in ${goal.row} 0`)], heap = new Heap(), best = new Map(), came = new Map(), key = (x, y, way) => (x * tall + y) * 4 + way;
      for (const [x, y, way, port] of this.doors(n)) {
        const state = key(x, y, way), cost = way === this.exits.get(n)[0] ? 0 : 30;
        best.set(state, cost); came.set(state, { before: null, port });
        heap.push([Math.abs(px[x] - gx) + Math.abs(py[y] - gy), cost, state]);
      }
      const off = (turn, x, y) => { const line = turn === UP || turn === DOWN ? this.xs[x] : this.ys[y]; return line[0] === "in" ? 0 : OFF * Math.abs(line[2] - this.middle); }, spotOf = (state) => { const at = state >> 2; return [Math.floor(at / tall), at % tall]; };
      while (heap.size) {
        const [, cost, state] = heap.pop();
        if (cost > best.get(state)) continue;
        const way = state & 3, [x, y] = spotOf(state), here = y * wide + x, { before, port } = came.get(state);
        if (owner[here] === end && before !== null) { const [a, b] = spotOf(before); if (owner[b * wide + a] !== end) return this.way(state, came, spotOf, this.doorIn(end, x, y, way)); }
        const inside = owner[here] === start, full = this.flat[here] || this.upright[here];
        for (let turn = 0; turn < 4; turn += 1) {
          const [dx, dy] = MOVES[turn], a = x + dx, b = y + dy;
          if (turn === (way ^ 1) || a < 0 || a >= wide || b < 0 || b >= tall || (turn !== way && (inside || full))) continue;
          const there = b * wide + a, [line, other] = dx ? [this.flat, this.upright] : [this.upright, this.flat], id = owner[there];
          if (line[there] || (id !== null && id !== start && id !== end) || (id === start && !inside)) continue;
          let price = cost;
          if (id === end) { if (!this.doorIn(id, a, b, turn)) continue; price += (dy ? this.xs[a][2] : this.ys[b][2]) ? BESIDE : 0; }
          price += (Math.abs(px[a] - px[x]) + Math.abs(py[b] - py[y])) * (turn === LEFT && !back ? BACKWARDS : 1);
          price += other[there] ? CROSS : 0;
          price += turn === way ? 0 : BEND + off(turn, x, y);
          const next = key(a, b, turn);
          if (price < (best.get(next) ?? 1e9)) { best.set(next, price); came.set(next, { before: state, port }); heap.push([price + Math.abs(px[a] - gx) + Math.abs(py[b] - gy), price, next]); }
        }
      }
      return null;
    }
    way(last, came, spotOf, into) {
      const points = [], out = came.get(last).port;
      for (let state = last; state !== null; state = came.get(state).before) points.unshift(spotOf(state));
      return { points: points.filter((here, i) => !i || i === points.length - 1 || (points[i - 1][0] === here[0]) !== (here[0] === points[i + 1][0])), out, into };
    }

    /* ---------- the finished sheet ---------- */
    sheet(ways, head) {
      const across = new Set(), down = new Set();
      for (const { points } of ways.values()) for (let i = 1; i < points.length; i += 1) {
        const [one, two] = [points[i - 1], points[i]];
        if (one[0] === two[0] && this.xs[one[0]][0] === "gap") across.add(this.xs[one[0]]);
        if (one[1] === two[1] && this.ys[one[1]][0] !== "in") down.add(this.ys[one[1]]);
      }
      const { px, py, wide, high, lanes: tall } = this.measure([...across], [...down], head), { spots, lanes, flow } = this, pools = [];
      lanes.forEach((lane, n) => { [lane.y, lane.h] = tall[n]; });
      for (const spot of spots.values()) {
        const { w, h } = spot.box, low = spot.store;
        spot.box = box(px.get(`in ${spot.column} 0`) - w / 2, py.get(`in ${spot.row} 0`) - h / 2, w, h);
        if (low) spot.store = box(spot.box.x + low.x, spot.box.y + low.y, low.w, low.h);
      }
      const edge = (port) => {
        const [id, side, away] = port.split(" ").map((one, i) => (i ? Number(one) : one)), { box: own, box: { middle: [x, y] } } = spots.get(id), slim = [ASK, ALL].includes(flow.nodes.get(id).kind) ? Math.abs(away) : 0, far = (side === LEFT || side === RIGHT ? own.w : own.h) / 2 - slim;
        return side === LEFT || side === RIGHT ? [x + (side === RIGHT ? far : -far), y + away] : [x + away, y + (side === DOWN ? far : -far)];
      };
      const line = ({ points, out, into }) => [edge(out), ...points.slice(1, -1).map(([x, y]) => [px.get(this.xs[x].join(" ")), py.get(this.ys[y].join(" "))]), edge(into)].filter((one, k, all) => !k || one[0] !== all[k - 1][0] || one[1] !== all[k - 1][1]);
      for (const lane of lanes) { const first = pools[lane.pool]; if (first) pools[lane.pool] = box(0, first.y, wide, lane.y + lane.h - first.y); else pools.push(box(0, lane.y, wide, lane.h)); }
      return { flow, lanes, spots, lines: new Map([...ways].map(([n, way]) => [n, line(way)])), head, wide, high, pools };
    }
  }
  /** The smallest entry first: [how far in all, price so far, state]. */
  class Heap {
    constructor() { this.all = []; }
    get size() { return this.all.length; }
    static before(a, b) { return a[0] - b[0] || a[1] - b[1] || a[2] - b[2]; }
    push(one) {
      const { all } = this;
      let at = all.push(one) - 1;
      while (at) { const up = (at - 1) >> 1; if (Heap.before(all[up], one) <= 0) break; all[at] = all[up]; at = up; }
      all[at] = one;
    }
    pop() {
      const { all } = this, first = all[0], one = all.pop();
      if (!all.length) return first;
      let at = 0;
      for (;;) { let low = 2 * at + 1; if (low >= all.length) break; if (low + 1 < all.length && Heap.before(all[low + 1], all[low]) < 0) low += 1; if (Heap.before(all[low], one) >= 0) break; all[at] = all[low]; at = low; }
      all[at] = one;
      return first;
    }
  }

  /** The question at each diamond, and the names beside its corners. */
  function nameWays(sheet, exits) {
    const say = (id, of, lines, x, y, anchor = "start") => { const wide = widest(lines); sheet.words.push({ id, of, lines, anchor, box: box(x - { start: 0, middle: wide / 2, end: wide }[anchor], y, wide, WORD_LINE * lines.length) }); };
    for (const [id, spot] of sheet.spots) {
      const { kind } = sheet.flow.nodes.get(id), [x, y] = spot.box.middle, half = spot.box.w / 2, used = usedOf(sheet.flow, exits, id), top = over(half, used);
      if ([ASK, ALL].includes(kind) && spot.lines.length) {
        const high = WORD_LINE * spot.lines.length;
        if (!used.has(`${UP} 0`)) say(id, kind, spot.lines, x, y - top - high, "middle");
        else if (!used.has(`${DOWN} 0`)) say(id, kind, spot.lines, x, y + half + 7, "middle");
        else say(id, kind, spot.lines, x - 10, y - half + 4 - high, "end");
      } else if ([START, END].includes(kind) && spot.lines.length) say(id, kind, spot.lines, x, y + half + 6, "middle");
      const tight = [...used.values()].some((one) => one.away);
      for (const { side, away, n, arrow: { name } } of used.values()) {
        if (!name) continue;
        const lines = wayWords(name, tight), high = WORD_LINE * lines.length;
        if (side === RIGHT) say(id, n, lines, x + half + 9, y + away - 4 - high); else say(id, n, lines, x + 8, side === DOWN ? y + half + 5 : y - top - high);
      }
    }
  }

  return { open, START, END, STEP, ASK, ALL, TASK_TEXT, TASK_LINE, WHO, WHO_LINE, WORD, WORD_LINE, SIGN_ROOM, HEAD_TEXT, HEAD_LINE, HEAD_ROOM, SIDE };
})();
if (typeof module === "object") module.exports = Weave;
