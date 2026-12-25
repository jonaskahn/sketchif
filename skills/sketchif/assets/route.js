/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Right-angle arrows on the same grid as the boxes. The twin of `route.py`: the same prices and the
 * same order, so a box that somebody moves gets the arrows that the script would draw. Two arrows
 * may cross, but they never share a piece of line, and no arrow goes through a box. */
const Route = (() => {
  "use strict";
  const { UNIT, GROUP_PAD } = Place, SIGN = [36, 30];
  // Every price is ten times bigger than it reads, so all of them are whole numbers.
  const STEP = 10, BEND = 90, CROSS = 70, ALONG_BORDER = 30, TOO_CLOSE = 20, OFF_CENTRE = 20, HURRY = 11;
  const STUB = 2, WORDS_REACH = 8, AROUND = 9, FAR = 2 ** 40, WAYS = { right: 0, left: 1, down: 2, up: 3 };
  const cells = (value) => Math.floor(value / UNIT);

  /** Find a line for every link: a Map from the link's key to [[x, y], ...]. The last point is the
   *  arrow's tip. A link without a way isn't in it. The links in `first` choose before the others.
   *  With `draft`, nobody tidies the ends: that is enough while somebody drags. The lines in `fixed`
   *  are there already, as in a tree, and the others go around them. */
  function lines(drawing, boxes, borders, first = new Set(), draft = false, fixed = null) {
    if (fixed && fixed.size === drawing.links.size) return fixed;
    const board = new Board(drawing, boxes, borders), far = new Map();
    board.there = [...fixed || []].map(([, line]) => line.map(([x, y]) => board.cell(cells(x), cells(y))));
    if (fixed) {
      board.feet = new Map([...board.signs.keys()].map((id) => [id, []]));
      [...fixed.keys()].forEach((key, i) => board.feet.get(drawing.links.get(key).end)?.push(board.there[i]));
    }
    for (const link of drawing.links.values()) {
      const [a, b] = [boxes.get(link.start).middle, boxes.get(link.end).middle];
      far.set(link, Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]));
    }
    const links = [...drawing.links.values()].filter((link) => !fixed?.has(link.key)).sort((a, b) => first.has(b.key) - first.has(a.key) || far.get(a) - far.get(b));
    let chosen = routeAll(board, links, new Map());
    if (!draft) {
      const final = routeAll(board, links, spread(chosen, links, boxes));
      if (final.size >= chosen.size) chosen = final;
    }
    return new Map([...fixed || [], ...[...chosen].map(([key, line]) => [key, line.map(([x, y]) => [x * UNIT, y * UNIT])])]);
  }

  /** The grid as flat lists. A cell is one number, and a rim of walls keeps lines inside. `price[0]` is
   *  what a flat step into a cell costs and `price[1]` an upright one. 0: nothing can go there. */
  class Board {
    constructor(drawing, boxes, borders) {
      this.sides = new Map([...boxes].map(([id, one]) => [id, [one.x, one.y, one.right, one.bottom].map(cells)]));
      this.marked = drawing.fates;
      this.words = new Map([...drawing.links.values()].map((link) => {
        const wide = Place.labelWidth(link.words, drawing.numbers.get(link.key)?.length);
        return [link.key, wide ? 1 + Math.ceil((wide / 2 + 3) / UNIT) : 0];
      }));
      const edge = Place.around([...[...boxes.values()].map((one) => Place.grow(one, AROUND * UNIT)), ...[...borders.values()].map((one) => Place.grow(one, 4 * UNIT))]);
      this.left = cells(edge.x); this.top = cells(edge.y);
      this.wide = cells(edge.right) + 1 - this.left; this.high = cells(edge.bottom) + 1 - this.top;
      this.moves = [1, -1, this.wide, -this.wide];
      const size = this.wide * this.high;
      this.price = [new Int32Array(size).fill(STEP), new Int32Array(size).fill(STEP)];
      this.room = new Uint8Array(size).fill(WORDS_REACH + 1);
      const { left, top, wide, high } = this;
      this.walls(left, left + wide, top, top + 1); this.walls(left, left + wide, top + high - 1, top + high);
      this.walls(left, left + 1, top, top + high); this.walls(left + wide - 1, left + wide, top, top + high);
      for (const [l, t, r, b] of this.sides.values()) {
        this.walls(l - 1, r + 2, t - 1, b + 2);
        for (let y = t; y <= b; y += 1) this.leaveRoom(this.room, l, r, y);
      }
      // A box that needs causes has its sign below. In a tree, the lines into it come together there.
      this.signs = new Map([...boxes].map(([id, one]) => [id, signBox(drawing.parts.get(id), one)]).filter(([, sign]) => sign));
      for (const sign of this.signs.values()) this.walls(cells(sign.x), cells(sign.x) + cells(sign.w) + 1, cells(sign.y), Math.ceil(sign.bottom / UNIT) + 1);
      this.there = []; this.feet = new Map();
      for (const [id, border] of borders) this.border(border, Place.titleWidth(drawing.groups.get(id).name));
    }

    cell(x, y) { return (y - this.top) * this.wide + x - this.left; }
    point(cell) { return [cell % this.wide + this.left, Math.floor(cell / this.wide) + this.top]; }

    walls(fromX, toX, fromY, toY) {
      for (let y = fromY; y < toY; y += 1) for (let x = fromX; x < toX; x += 1) this.shut(this.cell(x, y));
    }
    shut(cell) { this.price[0][cell] = this.price[1][cell] = 0; }

    /** Remember how far the next thing is, so that words fit beside an upright line. */
    leaveRoom(room, left, right, y) {
      for (let far = 1; far <= WORDS_REACH; far += 1) for (const x of [left - far, right + far]) {
        if (x < this.left || x - this.left >= this.wide) continue;
        const cell = this.cell(x, y);
        if (far < room[cell]) room[cell] = far;
      }
    }

    border(border, title) {
      const [left, top, right, bottom] = [border.x, border.y, border.right, border.bottom].map(cells), [flat, upright] = this.price;
      const dearer = (price, cell) => { if (price[cell]) price[cell] += ALONG_BORDER; };
      for (let x = left; x <= right; x += 1) { dearer(flat, this.cell(x, top)); dearer(flat, this.cell(x, bottom)); }
      for (let y = top; y <= bottom; y += 1) { dearer(upright, this.cell(left, y)); dearer(upright, this.cell(right, y)); }
      this.walls(left + 1, left + cells(GROUP_PAD + title) + 3, top + 1, top + 3);
    }

    /** Every place where a line can touch the box: [port, way out, extra price]. */
    ports(id, wanted) {
      const [left, top, right, bottom] = this.sides.get(id), out = [];
      const along = (low, high, spot) => Array.from({ length: high - low - 1 }, (_, i) => this.cell(...spot(low + 1 + i)));
      const sides = { right: along(top, bottom, (y) => [right, y]), left: along(top, bottom, (y) => [left, y]), down: along(left, right, (x) => [x, bottom]), up: along(left, right, (x) => [x, top]) };
      // The mark of the main run sits on the upper right corner.
      if (this.marked.has(id)) { sides.right.shift(); sides.up.pop(); }
      // Its sign hangs in the middle of the lower side.
      if (this.signs.has(id)) sides.down = sides.down.filter((_, i) => Math.abs(left + 1 + i - (left + right) / 2) > 2);
      for (const [side, spots] of Object.entries(sides)) {
        const best = wanted?.[0] === side ? wanted[1] : (spots.length - 1) / 2, away = !wanted || wanted[0] === side ? 0 : BEND;
        spots.forEach((spot, i) => out.push([spot, WAYS[side], away + Math.trunc(Math.abs(i - best) * OFF_CENTRE)]));
      }
      return out;
    }
  }

  /** What the lines that are already there change: prices, room, and cells without a turn. */
  class Taken {
    constructor(board) {
      this.board = board;
      this.price = board.price.map((one) => one.slice());
      this.room = board.room.slice();
      this.used = new Uint8Array(this.room.length);
      this.beside = [new Uint8Array(this.room.length), new Uint8Array(this.room.length)];
      this.feet = new Map([...board.feet].map(([id, all]) => [id, [...all]]));
      const seen = new Set();
      for (const line of board.there) for (let i = 1; i < line.length; i += 1) {
        const key = `${line[i - 1]} ${line[i]}`;
        if (!seen.has(key)) this.add([line[i - 1], line[i]]);
        seen.add(key);
      }
    }

    /** Take the cells of one line. `line` has the cells where it starts, turns and ends. */
    add(line) {
      const { board, used } = this;
      for (let i = 1; i < line.length; i += 1) {
        const low = Math.min(line[i - 1], line[i]), high = Math.max(line[i - 1], line[i]);
        const upright = Number((high - low) % board.wide === 0 && high - low >= board.wide), [step, aside] = upright ? [board.wide, 1] : [1, board.wide];
        const along = this.price[upright], across = this.price[1 - upright], beside = this.beside[upright];
        for (let cell = low; cell <= high; cell += step) {
          along[cell] = 0;
          if (used[cell]) across[cell] = 0; else if (across[cell]) across[cell] += CROSS;
          used[cell] = 1;
          for (const near of [cell - aside, cell + aside]) if (!beside[near]) { beside[near] = 1; if (along[near]) along[near] += TOO_CLOSE; }
          if (upright) { const [x, y] = board.point(cell); board.leaveRoom(this.room, x, x, y); }
        }
      }
      for (const corner of line) this.price[0][corner] = this.price[1][corner] = 0;
    }

    /** The cell where a line can begin to turn, or -1 when somebody is in the way. */
    gate(port, out, join = false) {
      const step = this.board.moves[out], gate = port + STUB * step;
      return (this.used[port] && !join) || this.used[port + step] || this.used[gate] || !this.board.price[0][gate] ? -1 : gate;
    }
  }

  /** The states that wait, the cheapest one first. Of two with one price, the smaller state comes first. */
  class Queue {
    constructor() { this.costs = []; this.states = []; }
    get size() { return this.costs.length; }
    /** Does this one come before the one at place `i`? */
    before(cost, state, i) { return cost < this.costs[i] || (cost === this.costs[i] && state < this.states[i]); }
    put(i, cost, state) { this.costs[i] = cost; this.states[i] = state; }
    push(cost, state) {
      let i = this.size;
      for (let up = (i - 1) >> 1; i && this.before(cost, state, up); up = (i - 1) >> 1) { this.put(i, this.costs[up], this.states[up]); i = up; }
      this.put(i, cost, state);
    }
    pop() {
      const out = [this.costs[0], this.states[0]], cost = this.costs.pop(), state = this.states.pop(), { size } = this;
      let i = 0;
      for (let down = 1; down < size; down = 2 * i + 1) {
        if (down + 1 < size && this.before(this.costs[down + 1], this.states[down + 1], down)) down += 1;
        if (this.before(cost, state, down)) break;
        this.put(i, this.costs[down], this.states[down]); i = down;
      }
      if (size) this.put(i, cost, state);
      return out;
    }
  }

  function routeAll(board, links, wanted) {
    let order = links, best = new Map();
    for (let n = 0; n < 4; n += 1) {
      const taken = new Taken(board), found = new Map(), failed = new Set();
      for (const link of order) {
        const line = search(board, taken, link, wanted);
        if (!line) { failed.add(link); continue; }
        found.set(link.key, line.map((cell) => board.point(cell)));
        taken.add(line);
        taken.feet.get(link.end)?.push(line);
      }
      if (found.size > best.size) best = found;
      if (!failed.size) break;
      order = [...failed, ...order.filter((link) => !failed.has(link))];
    }
    return best;
  }

  /** Where the sign of a box that needs causes stands. */
  const signBox = (part, one) => (part.needs === null ? null : Place.box(Math.trunc(one.middle[0] - SIGN[0] / 2), one.bottom, ...SIGN));

  /** Where a line can come to the sign under a box: at its foot, or into a line that goes there already. An
   *  arrow into the box itself would say that this cause alone is enough: [gate, inward, extra price, the rest of the way]. */
  function joins(board, taken, id) {
    const [left, , right, bottom] = board.sides.get(id), lines = taken.feet.get(id), middle = Math.floor((left + right) / 2), foot = Math.ceil(board.signs.get(id).bottom / UNIT), out = [];
    if (!lines.length) {
      const gate = board.cell(middle, foot + STUB);
      return board.price[1][gate] && !taken.used[gate] ? [[gate, WAYS.up, 0, [board.cell(middle, bottom)]]] : [];
    }
    for (const line of lines) for (let i = 1; i < line.length; i += 1) {
      const one = line[i - 1], two = line[i], flat = board.point(one)[1] === board.point(two)[1], step = flat ? 1 : board.wide;
      for (let cell = Math.min(one, two); cell <= Math.max(one, two); cell += step) {
        if (board.point(cell)[1] <= foot) continue;
        for (const way of Object.values(WAYS)) {
          const gate = taken.gate(cell, way, true);
          if (gate > 0) out.push([gate, way ^ 1, flat || cell === one || cell === two ? 0 : BEND, [cell, ...line.slice(cell === two ? i + 1 : i)]]);
        }
      }
    }
    return out;
  }

  /** The cheapest way for one link, as the cells where it starts, turns and ends. */
  function search(board, taken, link, wanted) {
    const { wide, moves } = board, { price, used, room } = taken, arrivals = new Map(), tails = new Map();
    const arrive = (gate, ...how) => { if (!arrivals.has(gate)) arrivals.set(gate, []); arrivals.get(gate).push(how); };
    if (taken.feet.has(link.end)) for (const [gate, inward, extra, [cell, ...tail]] of joins(board, taken, link.end)) { arrive(gate, inward, extra, cell); tails.set(cell, tail); }
    else for (const [port, out, extra] of board.ports(link.end, wanted.get(`${link.key} end`))) {
      const gate = taken.gate(port, out);
      if (gate >= 0) arrive(gate, out ^ 1, extra, port);
    }
    if (!arrivals.size) return null;
    const guess = guesses(board, link.end), cost = new Float64Array(4 * used.length).fill(FAR), before = new Int32Array(4 * used.length), queue = new Queue();
    for (const [port, out, extra] of board.ports(link.start, wanted.get(`${link.key} start`))) {
      const gate = taken.gate(port, out), state = 4 * gate + out;
      if (gate < 0 || extra >= cost[state]) continue;
      cost[state] = extra; before[state] = -port;
      queue.push(extra + guess(gate), state);
    }
    const words = board.words.get(link.key), done = new Uint8Array(cost.length);
    let best = FAR, end = null;
    while (queue.size) {
      const [hope, state] = queue.pop();
      if (hope >= best) break;
      if (done[state]) continue;
      done[state] = 1;
      const soFar = cost[state], cell = state >> 2, way = state & 3;
      for (const [inward, extra, port] of arrivals.get(cell) || []) {
        if (inward !== way && (inward === (way ^ 1) || used[cell])) continue;
        const whole = soFar + extra + (inward === way ? 0 : BEND);
        if (whole < best) { best = whole; end = [state, port, inward]; }
      }
      for (const step of used[cell] ? [way] : [way, way ^ 2, way ^ 3]) {
        const ahead = cell + moves[step], toll = price[step >> 1][ahead];
        if (!toll) continue;
        const now = soFar + toll + (step === way ? 0 : BEND) + (step > 1 && room[ahead] < words ? STEP : 0), next = 4 * ahead + step;
        if (now >= cost[next]) continue;
        cost[next] = now; before[next] = state;
        queue.push(now + guess(ahead), next);
      }
    }
    return end && [...trace(before, ...end), ...tails.get(end[1]) || []];
  }

  /** What the rest of the way costs at least, from any cell. */
  function guesses(board, id) {
    const [left, top, right, bottom] = board.sides.get(id);
    const far = (long, low, high) => Array.from({ length: long }, (_, i) => HURRY * Math.max(low - i, 0, i - high));
    const across = far(board.wide, left - STUB - board.left, right + STUB - board.left), down = far(board.high, top - STUB - board.top, bottom + STUB - board.top);
    return (cell) => across[cell % board.wide] + down[Math.floor(cell / board.wide)];
  }

  function trace(before, state, port, inward) {
    const line = [port];
    let way = inward, at = state;
    while (at >= 0) {
      if ((at & 3) !== way) { line.push(at >> 2); way = at & 3; }
      at = before[at];
    }
    return [-at, ...line.reverse()];
  }

  /** Where each line should touch its boxes, so that the lines on one side stand well apart. */
  function spread(found, links, boxes) {
    const sides = new Map(), wanted = new Map();
    for (const link of links) {
      const line = found.get(link.key);
      if (!line) continue;
      for (const [end, id, port, next, other] of [["start", link.start, line[0], line[1], link.end], ["end", link.end, line.at(-1), line.at(-2), link.start]]) {
        const beside = next[1] === port[1], side = beside ? (next[0] > port[0] ? "right" : "left") : next[1] > port[1] ? "down" : "up", key = `${id} ${side}`;
        if (!sides.has(key)) sides.set(key, { id, side, beside, ends: [] });
        sides.get(key).ends.push([boxes.get(other).middle[beside ? 1 : 0], link.key, end]);
      }
    }
    for (const { id, side, beside, ends } of sides.values()) {
      const one = boxes.get(id), spots = cells(beside ? one.h : one.w) - 1, middle = (ends.length - 1) / 2;
      const apart = middle ? Math.min(beside ? 2 : 5, (spots - 1) / (ends.length - 1)) : 0;
      ends.sort(inOrder).forEach(([, key, end], i) => wanted.set(`${key} ${end}`, [side, Place.round((spots - 1) / 2 + (i - middle) * apart)]));
    }
    return wanted;
  }
  /** Two lists in order: the first value that isn't the same decides. */
  const inOrder = (a, b) => { const i = a.findIndex((value, n) => value !== b[n]); return i < 0 ? 0 : a[i] < b[i] ? -1 : 1; };

  return { lines, inOrder, signBox };
})();
if (typeof module === "object") module.exports = Route;
