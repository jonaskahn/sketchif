/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Places from the top to the bottom, for `"shape": "tree"`, and the arrows that part below a box. The
 * twin of `tree.py`, so a tree that people change in the page stays the tree that the script draws. */
const Tree = (() => {
  "use strict";
  const { UNIT, GROUP_PAD, GROUP_TITLE, box, grow, hits, up } = Place;
  const SIBLING = 48, COUSIN = 72, BESIDE = 48, STACK = 24, TRUNK = 24, STUB = 36, WORDS = 60, TRACK = 12, APART = 24, HEAD = 38, SIGN = 36, PORTS = 48, TURNS = 24;
  const sum = (all) => all.reduce((one, two) => one + two, 0), mean = (all, otherwise) => (all.length ? sum(all) / all.length : otherwise);
  const pairs = (list) => list.slice(1).map((one, i) => [list[i], one]), group = (table, key) => { if (!table.has(key)) table.set(key, []); return table.get(key); };
  const order = Route.inOrder;

  /** Who hangs below whom. `below` and `above` have the parts in the order of the data, `left` the ones who
   *  left at a step, and `ids` are all the others. */
  function open(drawing) {
    const words = new Map([...drawing.links.values()].map((link) => [link.key, Place.labelWidth(link.words, drawing.numbers.get(link.key)?.length)]));
    const causes = new Set(drawing.causes.causes.keys()), links = [...drawing.links.values()];  // these stand below what they lead to
    for (;;) {
      const more = links.filter((one) => causes.has(one.start) && !causes.has(one.end)).map((one) => one.end);
      if (!more.length) break;
      for (const id of more) causes.add(id);
      for (const one of links) if (more.includes(one.end)) causes.add(one.start);
    }
    const ends = new Map(links.map((link) => [link.key, causes.has(link.end) ? [link.end, link.start] : [link.start, link.end]])), into = new Map(), out = new Map(), left = new Map();
    for (const id of drawing.parts.keys()) { into.set(id, []); out.set(id, []); left.set(id, []); }
    for (const [upper, lower] of ends.values()) if (!out.get(upper).includes(lower)) { out.get(upper).push(lower); into.get(lower).push(upper); }
    for (const [key, [upper, lower]] of ends) {
      const { why } = drawing.links.get(key);
      if (why !== undefined && why !== null && into.get(lower).length === 1 && !out.get(lower).length && !left.get(upper).includes(lower)) left.get(upper).push(lower);
    }
    const gone = new Set([...left.values()].flat()), ids = [...drawing.parts.keys()].filter((id) => !gone.has(id)), { level, back } = levels(ids, out, into);
    const below = new Map(ids.map((id) => [id, out.get(id).filter((one) => !gone.has(one) && !back.has(`${id} ${one}`))])), above = new Map(ids.map((id) => [id, ids.filter((one) => below.get(one).includes(id))]));
    const tree = { drawing, words, ends, left, ids, level, below, above, real: !back.size, signs: [...drawing.parts.values()].some((part) => part.needs !== null) };
    tree.sizes = sizes(tree);
    return tree;
  }

  /** The row of each part, and the links that lead back up to where the way came from. */
  function levels(ids, out, into) {
    const state = new Map(), back = new Set(), all = [], mine = new Set(ids);
    const visit = (id) => {
      state.set(id, "open");
      for (const other of out.get(id)) {
        if (state.get(other) === "open") back.add(`${id} ${other}`);
        else if (mine.has(other) && !state.has(other)) visit(other);
      }
      state.set(id, "done");
      all.unshift(id);
    };
    for (const id of [...ids.filter((one) => !into.get(one).length), ...ids.filter((one) => into.get(one).length)]) if (!state.has(id)) visit(id);
    const level = new Map(all.map((id) => [id, 0]));
    for (const id of all) for (const other of out.get(id)) if (mine.has(other) && !back.has(`${id} ${other}`)) level.set(other, Math.max(level.get(other), level.get(id) + 1));
    for (const id of all) {  // a box with nothing above it stands close to what hangs below it
      const next = out.get(id).filter((other) => mine.has(other)).map((other) => level.get(other));
      if (next.length && !into.get(id).length) level.set(id, Math.max(0, Math.min(...next) - 1));
    }
    return { level, back };
  }

  /** The boxes of a tree are equally wide, and as high as the others in their row. So nobody reads a meaning into a bigger one. */
  function sizes({ drawing, ids, left, level }) {
    const own = new Map([...drawing.parts].map(([id, part]) => [id, Place.size(part, drawing.show)])), aside = [...left.values()].flat(), high = new Map();
    for (const id of ids) high.set(level.get(id), Math.max(high.get(level.get(id)) || 0, own.get(id)[1]));
    const wide = width(drawing, ids, own), other = width(drawing, aside, own);
    return new Map([...ids.map((id) => [id, [Math.max(wide, own.get(id)[0]), high.get(level.get(id))]]), ...aside.map((id) => [id, [Math.max(other, own.get(id)[0]), own.get(id)[1]]])]);
  }
  /** The width of the widest one. Boxes with a saved place never move, so they only get as wide as they have room for. */
  function width(drawing, ids, own) {
    const all = ids.map((id) => own.get(id)[0]), mine = new Set(ids), spots = [...drawing.places].filter(([id]) => mine.has(id)).map(([, at]) => at);
    let wide = Math.max(0, ...all);
    spots.forEach((a, i) => spots.slice(i + 1).forEach((b) => { if (Math.abs(a[1] - b[1]) < 2 * STUB && Math.abs(a[0] - b[0]) >= Math.min(...all)) wide = Math.min(wide, Math.abs(a[0] - b[0]) - APART); }));
    return Math.max(0, Math.floor(wide / 24) * 24);
  }

  /* ---------- places ---------- */

  /** Places as if there were none before, or null when the groups cut through the tree. */
  function fresh(tree, room = 0) {
    const { drawing, ids, level } = tree, middle = forest(tree) || mixed(tree), rows = new Map(), found = new Map();
    for (const id of ids) group(rows, level.get(id)).push(id);
    const numbers = [...rows.keys()].sort((a, b) => a - b), gap = TRUNK + (tree.signs ? SIGN : 0) + 2 * UNIT * room + Math.max(...numbers.map((n) => need(tree, rows.get(n), middle)));
    let y = 0;
    for (const n of numbers) {
      if (n && rows.get(n).some((id) => newGroup(tree, id))) y += GROUP_TITLE + GROUP_PAD;
      let low = y;
      for (const id of rows.get(n)) {
        const [wide, high] = tree.sizes.get(id);
        found.set(id, box(middle.get(id) - Math.floor(wide / 2), y, wide, high));
        low = Math.max(low, y + high, putLeft(tree, found, id));
      }
      y = low + gap;
    }
    const start = Math.min(...[...found.values()].map((one) => one.x)), out = new Map([...drawing.parts.keys()].map((id) => [id, Place.shift(found.get(id), -start, 0)]));
    return apart(drawing, out) ? out : null;
  }
  /** True when no stranger and no other group comes near the border of a group. */
  function apart(drawing, boxes) {
    const all = [...Place.borders(drawing, boxes)], around = (id) => { const out = new Set(); for (let at = id; at; at = drawing.groups.get(at).group) out.add(at); return out; };
    return all.every(([id, border]) => {
      const wide = grow(border, UNIT);
      return [...boxes].every(([part, one]) => around(drawing.parts.get(part).group).has(id) || !hits(wide, one)) && all.every(([other, one]) => other === id || around(other).has(id) || around(id).has(other) || !hits(wide, one));
    });
  }

  /** The ones who left stand one below the other. Returns how far down they reach. */
  function putLeft({ left, sizes }, found, id) {
    const one = found.get(id);
    let { y } = one;
    for (const other of left.get(id)) {
      found.set(other, box(one.right + BESIDE, y, ...sizes.get(other)));
      y = found.get(other).bottom + STACK;
    }
    return y - STACK;
  }

  /** How much room the arrows into this row need: words, and flat lines above each other. */
  function need({ words, ends, level, above, below }, row, middle) {
    const said = [...ends].some(([key, [upper, lower]]) => words.get(key) && row.includes(lower) && level.has(upper));
    const spans = [...new Set(row.flatMap((id) => above.get(id)))].map((upper) => { const some = [middle.get(upper), ...below.get(upper).filter((id) => row.includes(id)).map((id) => middle.get(id))]; return [Math.min(...some), Math.max(...some)]; });
    return (said ? WORDS : STUB) + TRACK * Math.max(0, ...tracks(spans));
  }
  /** True when an arrow from above goes over the border of a group. */
  const groupOf = ({ drawing }, id) => drawing.parts.get(id).group, newGroup = (tree, id) => tree.above.get(id).some((upper) => groupOf(tree, upper) !== groupOf(tree, id));

  /** How far a box and what belongs to it reach: [to the left, to the right]. */
  function reach({ words, ends, sizes, left }, id) {
    const half = sizes.get(id)[0] / 2, said = [...ends].filter(([key, [, lower]]) => lower === id && words.get(key)).map(([key]) => words.get(key) / 2 + 6 - SIBLING / 2), wide = Math.max(half, ...said, 0);
    return [wide, left.get(id).length ? half + BESIDE + Math.max(...left.get(id).map((other) => sizes.get(other)[0])) : wide];
  }
  /** The room between two neighbours in a row. */
  function between(tree, one, two) {
    if (groupOf(tree, one) !== groupOf(tree, two)) return 2 * GROUP_PAD + APART;
    return tree.above.get(one).some((id) => tree.above.get(two).includes(id)) ? SIBLING : COUSIN;
  }

  /** The middle of each box in a tree, or null when it is too tangled for this. Every branch is as narrow
   *  as it can be, and its top stands exactly in the middle. The edges of a branch are a Map from a row to
   *  [left, the box there, right, the box there]. */
  function forest(tree) {
    const { ids, above, below, level, left } = tree, others = new Map(ids.map((id) => [id, loose(tree, id)]));
    const main = new Map(ids.map((id) => [id, above.get(id).filter((one) => !others.get(id).includes(one))])), hung = new Map(ids.map((id) => [id, below.get(id).filter((one) => main.get(one).length === 1 && main.get(one)[0] === id)]));
    if (!tree.real || [...main.values()].some((some) => some.length > 1)) return null;
    if ([...hung.values()].some((some) => some.slice(1, -1).some((id) => others.get(id).length))) return null;  // these would have to come in from above, through the arrows of the others
    const shift = new Map(), from = new Map();

    const visit = (id) => {
      const some = hung.get(id), { spots, edges: all } = sideBySide(tree, some.map(visit)), half = spots.length ? Math.floor(spots.at(-1) / 2) : 0;
      some.forEach((other, i) => { shift.set(other, spots[i] - half); from.set(other, id); });
      const edges = new Map([...all].map(([n, [a, i, b, j]]) => [n, [a - half, i, b - half, j]])), [l, r] = reach(tree, id), own = [-l, id, r, id];
      for (const other of new Set([...some.slice(-1), ...some.slice(0, 1)])) beside(id, other, other === some.at(-1) ? 1 : -1, own);
      edges.set(level.get(id), own);
      return framed(tree, id, edges, left);
    };
    /** More boxes above `lower` stand in the row of `id`, on the outer side of `lower`. */
    const beside = (id, lower, side, own) => others.get(lower).forEach((other, n) => {
      const wide = reach(tree, other), [edge, near] = side > 0 ? [own[2], own[3]] : [-own[0], own[1]];
      const free = edge + between(tree, near, other) + wide[side > 0 ? 0 : 1], want = side * shift.get(lower) + step(tree, lower) * (n + 0.5);
      shift.set(other, side * up(Math.max(free, want), UNIT)); from.set(other, id);
      if (side > 0) own.splice(2, 2, shift.get(other) + wide[1], other); else own.splice(0, 2, shift.get(other) - wide[0], other);
    });
    const top = (id) => {
      const edges = visit(id), some = others.get(id);
      if (some.length) {
        const { spots, edges: hat } = sideBySide(tree, some.map((one) => new Map([[0, [-reach(tree, one)[0], one, reach(tree, one)[1], one]]]))), half = Math.floor(spots.at(-1) / 2), [a, one, b, two] = hat.get(0);
        some.forEach((other, i) => { shift.set(other, spots[i] - half); from.set(other, id); });
        edges.set(level.get(id) - 1, [a - half, one, b - half, two]);
      }
      return edges;
    };
    const away = new Set([...others.values()].flat()), tops = ids.filter((id) => !main.get(id).length && !away.has(id)), { spots } = sideBySide(tree, tops.map(top));
    tops.forEach((id, i) => shift.set(id, spots[i]));
    const middle = (id) => shift.get(id) + (from.has(id) ? middle(from.get(id)) : 0);
    return new Map(ids.map((id) => [id, middle(id)]));
  }

  /** A whole branch in a group of its own needs all the room of its border, in every row. */
  function framed(tree, id, edges, left) {
    const waiting = [id], inside = [];
    while (waiting.length) { const now = waiting.pop(); inside.push(now); waiting.push(...tree.below.get(now) || [], ...left.get(now) || []); }
    const own = new Set(inside.map((one) => groupOf(tree, one))), [only] = own, outer = new Set(tree.above.get(id).map((one) => groupOf(tree, one)));
    if (own.size > 1 || only === null || (outer.size === 1 && outer.has(only))) return edges;
    const low = Math.min(...[...edges.values()].map(([a]) => a)), high = Math.max(...[...edges.values()].map(([, , b]) => b));
    return new Map(Array.from({ length: Math.max(0, tree.ids.length - tree.level.get(id)) }, (_, i) => [tree.level.get(id) + i, [low, id, high, id]]));
  }
  /** The boxes above this one that hang on nothing else, when it has several. */
  function loose({ above, below }, id) {
    return above.get(id).length > 1 ? above.get(id).filter((one) => !above.get(one).length && below.get(one).length === 1 && below.get(one)[0] === id) : [];
  }

  /** Where the top of each branch stands, and the edges of all of them. First everything moves to the left,
   *  then to the right, and the place between both is even. */
  function sideBySide(tree, branches) {
    if (!branches.length) return { spots: [], edges: new Map() };
    const low = pack(tree, branches), wide = up(low.at(-1), 24);  // so that the middle is on the grid
    const turned = [...branches].reverse().map((one) => new Map([...one].map(([n, [left, i, right, j]]) => [n, [-right, j, -left, i]])));
    const high = pack(tree, turned).reverse().map((spot) => wide - spot), wish = low.map((a, i) => Math.floor((a + high[i]) / 2 / UNIT) * UNIT), spots = pack(tree, branches, [...wish.slice(0, -1), wide]), edges = new Map();
    branches.forEach((one, i) => { for (const [n, [left, a, right, b]] of one) edges.set(n, [...(edges.get(n) || [left + spots[i], a]).slice(0, 2), right + spots[i], b]); });
    return { spots, edges };
  }
  /** The first free place for each branch, or its wish when that is further away. */
  function pack(tree, branches, wish) {
    const edge = new Map();
    return branches.map((one, i) => {
      let spot = wish ? wish[i] : 0;
      for (const [n, [left, id]] of one) if (edge.has(n)) { const [right, other] = edge.get(n); spot = Math.max(spot, right + between(tree, other, id) - left); }
      spot = up(spot, UNIT);
      for (const [n, [, , right, id]] of one) edge.set(n, [right + spot, id]);
      return spot;
    });
  }

  /** The middle of each box when some hang below several others: near all of them. An arrow over several
   *  rows has a place in each of them, which is a number here. */
  function mixed(tree) {
    const { ids, level, below } = tree, rows = Array.from({ length: Math.max(...level.values()) + 1 }, () => []), near = new Map(ids.map((id) => [id, [[], []]]));
    for (const id of ids) rows[level.get(id)].push(id);
    let count = 0;
    for (const upper of ids) for (const lower of below.get(upper)) {
      let before = upper;
      for (let n = level.get(upper) + 1; n < level.get(lower); n += 1) {
        const passing = count;
        count += 1;
        rows[n].push(passing); near.set(passing, [[before], []]); near.get(before)[1].push(passing);
        before = passing;
      }
      near.get(before)[1].push(lower); near.get(lower)[0].push(before);
    }
    const best = untangle(rows, near), friends = new Map([...near].map(([id, [a, b]]) => [id, [...a, ...b]])), wide = new Map([...near.keys()].map((id) => [id, level.has(id) ? reach(tree, id) : [0, 0]]));
    const steps = best.map((row) => pairs(row).map(([a, b]) => wide.get(a)[1] + wide.get(b)[0] + (level.has(a) && level.has(b) ? between(tree, a, b) : SIBLING))), middle = new Map(), lined = best.map((row, i) => [row, steps[i]]);
    for (const [row, far] of lined) row.forEach((id, n) => middle.set(id, n ? middle.get(row[n - 1]) + far[n - 1] : 0));
    for (let turn = 0; turn < TURNS; turn += 1) for (const [row, far] of turn % 2 ? lined : [...lined].reverse()) {
      const wish = row.map((id) => mean(friends.get(id).map((one) => middle.get(one)), middle.get(id))), low = [...wish], high = [...wish];
      far.forEach((one, n) => { low[n + 1] = Math.max(low[n + 1], low[n] + one); });
      for (let n = far.length - 1; n >= 0; n -= 1) high[n] = Math.min(high[n], high[n + 1] - far[n]);
      row.forEach((id, n) => middle.set(id, (low[n] + high[n]) / 2));
    }
    for (const [row, far] of lined) row.forEach((id, n) => {
      const least = n ? middle.get(row[n - 1]) + far[n - 1] : -Infinity, now = Place.snap(middle.get(id));
      middle.set(id, now < least ? up(least, UNIT) : now);
    });
    straighten(tree, lined, middle);
    return middle;
  }
  /** The order in each row with the fewest crossings. */
  function untangle(rows, near) {
    const tangles = (all) => {
      const seat = new Map(all.flatMap((row) => row.map((id, i) => [id, i])));
      let total = 0;
      for (const row of all) {
        const ways = row.flatMap((id) => near.get(id)[1].map((one) => [seat.get(id), seat.get(one)]));
        ways.forEach(([a, b], i) => { for (let k = 0; k < i; k += 1) total += (a - ways[k][0]) * (b - ways[k][1]) < 0; });
      }
      return total;
    };
    const all = rows.map((row) => [...row]);
    let best = rows.map((row) => [...row]), fewest = tangles(best);
    for (let turn = 0; turn < 16 && fewest; turn += 1) {
      const down = turn % 2 === 0;
      for (const row of down ? all : [...all].reverse()) {
        const seat = new Map(all.flatMap((one) => one.map((id, i) => [id, i]))), want = new Map(row.map((id) => [id, mean(near.get(id)[down ? 0 : 1].map((one) => seat.get(one)), seat.get(id))]));
        row.sort((a, b) => want.get(a) - want.get(b));
      }
      const now = tangles(all);
      if (now < fewest) { fewest = now; best = all.map((row) => [...row]); }
    }
    return best;
  }
  /** A box goes exactly to the middle of what hangs below it, or below what it hangs on, when its neighbours
   *  leave that much room. Long arrows at the edge of a row always do. */
  function straighten({ above, below, level }, lined, middle) {
    const gives = (beside) => !beside.some((id) => level.has(id));
    const hangs = (id) => !below.get(id)?.length || (below.get(id).length === 1 && above.get(id).length === 1 && below.get(above.get(id)[0]).length === 1);
    for (const [side, rows] of [[below, [...lined].reverse()], [above, lined]]) for (const [row, far] of rows) row.forEach((id, n) => {
      const some = (side.get(id) || []).map((one) => middle.get(one));
      if (!some.length || (side === above && !hangs(id))) return;
      const want = Math.floor((Math.min(...some) + Math.max(...some)) / 2 / UNIT) * UNIT;
      if ((gives(row.slice(0, n)) || want - middle.get(row[n - 1]) >= far[n - 1]) && (gives(row.slice(n + 1)) || middle.get(row[n + 1]) - want >= far[n])) middle.set(id, want);
    });
  }

  /** Groups that take whole rows are equally wide, like the parts of a form. */
  function borders({ drawing, ids, level }, found) {
    const rows = new Map();
    for (const id of ids) { const n = level.get(id); if (!rows.has(n)) rows.set(n, new Set()); rows.get(n).add(drawing.parts.get(id).group); }
    if (!found.size || [...drawing.groups.values()].some((one) => one.group !== null) || [...rows.values()].some((some) => some.size > 1 || some.has(null))) return found;
    const all = [...found.values()], left = Math.min(...all.map((one) => one.x)), right = Math.max(...all.map((one) => one.right));
    return new Map([...found].map(([id, one]) => [id, box(left, one.y, right - left, one.h)]));
  }

  /* ---------- arrows ---------- */

  /** The arrows with a simple way: `ways` is a Map from the link's key to its points. The others are missing,
   *  and `route.js` looks for their way. `bundles` are the sets that run as one line for a while. */
  function ways(tree, boxes, frames) {
    const lines = new Map(), bundles = [], titles = [...frames].map(([id, one]) => Place.titleBox(one, tree.drawing.groups.get(id).name));
    for (const [keys, make] of comings(tree, boxes)) {
      const some = keys.map((key) => [key, make(key)]).filter(([, line]) => line), free = some.filter(([key, line]) => clear(tree, key, line, boxes, titles, lines));
      for (const [key, line] of free) lines.set(key, line);
      if (free.length > 1) bundles.push(new Set(free.map(([key]) => key)));
    }
    return { ways: new Map([...lines].map(([key, line]) => [key, down(tree, key) ? line : [...line].reverse()])), bundles };
  }
  /** The arrows into each box with a sign: all of them come together under it. */
  const joined = ({ parts, links }, lines) => [...parts.values()].filter((part) => part.needs !== null).map((part) => new Set([...lines.keys()].filter((key) => links.get(key).end === part.id)));
  /** True when the arrow points down, away from the top. */
  const down = ({ ends, drawing }, key) => ends.get(key)[0] === drawing.links.get(key).start;

  /** The links that begin or end as one line, and how each one goes: [[keys, function]]. */
  function comings(tree, boxes) {
    const { ends, ids, left, above, below } = tree, first = new Map(), found = [], late = [], keyOf = (a, b) => first.get(`${a} ${b}`);
    for (const [key, [a, b]] of ends) if (!first.has(`${a} ${b}`)) first.set(`${a} ${b}`, key);
    for (const id of ids) {
      if (left.get(id).length) found.push([left.get(id).map((other) => keyOf(id, other)), (key) => aside(boxes, id, ends.get(key)[1])]);
      if (gathers(tree, id)) found.push([above.get(id).map((other) => keyOf(other, id)), (key) => gather(tree, boxes, ...ends.get(key))]);
      const keys = below.get(id).filter((one) => !gathers(tree, one)).map((one) => keyOf(id, one));
      if (keys.length) late.push([id, keys]);
    }
    const highest = (keys) => Math.min(...keys.map((key) => boxes.get(ends.get(key)[1]).y));
    const spans = late.map(([id, keys]) => { const some = [boxes.get(id).middle[0], ...keys.map((key) => port(tree, boxes, ...ends.get(key)))]; return [Math.min(...some), Math.max(...some), highest(keys)]; });
    tracks(spans).forEach((n, i) => { const [, keys] = late[i], low = highest(keys) - stub(tree, keys) - TRACK * n; found.push([keys, (key) => hang(tree, boxes, low, ...ends.get(key))]); });
    return found;
  }
  /** True when the arrows into this box can come together, because each begins alone. */
  const gathers = ({ above, below }, id) => above.get(id).length > 1 && above.get(id).every((other) => below.get(other).length === 1);
  /** How long the line above a box is. Words on one of them make room for all, and so does the border of a group. */
  const stub = (tree, keys) => ([...tree.ends].some(([key, [upper]]) => tree.words.get(key) && tree.level.has(upper)) || keys.some((key) => newGroup(tree, tree.ends.get(key)[1])) ? WORDS : STUB);
  /** Where an arrow comes into a box: in the middle, or beside the arrows of the others. */
  function port(tree, boxes, upper, lower) {
    const others = [...tree.above.get(lower)].sort((a, b) => order([boxes.get(a).middle[0], a], [boxes.get(b).middle[0], b]));
    return Math.trunc(boxes.get(lower).middle[0] + (others.indexOf(upper) - (others.length - 1) / 2) * step(tree, lower));
  }
  /** How far apart the arrows into a box are: with room for their words, if there is some. */
  function step({ above, words, ends, sizes }, id) {
    const many = above.get(id).length - 1, said = Math.max(...[...ends].filter(([, [, lower]]) => lower === id).map(([key]) => words.get(key)));
    return [up(Math.max(PORTS, said + 6), PORTS / 2), PORTS].find((one) => many * one <= sizes.get(id)[0] - PORTS) ?? PORTS / 2;
  }

  /** From a box down to a flat line at `low`, and from there to one of the boxes below. */
  function hang(tree, boxes, low, upper, lower) {
    const one = boxes.get(upper), two = boxes.get(lower), start = Math.trunc(one.middle[0]), end = port(tree, boxes, upper, lower);
    if (low < one.bottom + UNIT + (tree.drawing.parts.get(upper).needs === null ? 0 : SIGN) || two.y <= low) return null;
    return start === end ? [[start, one.bottom], [end, two.y]] : [[start, one.bottom], [start, low], [end, low], [end, two.y]];
  }
  /** Several boxes above one: their lines come together before they reach it. */
  function gather(tree, boxes, upper, lower) {
    const one = boxes.get(upper), two = boxes.get(lower), said = [...tree.ends].some(([key, [, end]]) => tree.words.get(key) && end === lower);
    const low = Math.max(...tree.above.get(lower).map((id) => boxes.get(id).bottom)) + (said ? WORDS : STUB), start = Math.trunc(one.middle[0]), end = Math.trunc(two.middle[0]);
    if (two.y < low + TRUNK) return null;
    return start === end ? [[start, one.bottom], [end, two.y]] : [[start, one.bottom], [start, low], [end, low], [end, two.y]];
  }
  /** To the right, to the ones who left. */
  function aside(boxes, upper, lower) {
    const one = boxes.get(upper), two = boxes.get(lower), y = Math.trunc(one.middle[1]), turn = one.right + BESIDE / 2, low = two.y + Math.min(STUB, Math.floor(two.h / 2));
    if (two.x <= turn) return null;
    return two.y < y && y < two.bottom ? [[one.right, y], [two.x, y]] : [[one.right, y], [turn, y], [turn, low], [two.x, low]];
  }

  /** True when nothing is in the way: no box, no name of a group, and no other line. */
  function clear({ ends }, key, line, boxes, titles, lines) {
    const near = [...[...boxes].filter(([id]) => !ends.get(key).includes(id)).map(([, one]) => grow(one, UNIT / 2)), ...titles];
    const thick = ([a, b]) => grow(box(Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])), 1);
    return pairs(line).every((piece) => !near.some((one) => hits(thick(piece), one))) && ![...lines.values()].some((other) => pairs(line).some((one) => pairs(other).some((two) => along(one, two))));
  }

  /** Where the words of each arrow stand: a Map from the link's key to their middle. All words of a row are level. */
  function spots(tree, lines) {
    const found = new Map();
    for (const [key, own] of lines) {
      const [upper, lower] = tree.ends.get(key);
      if (!tree.words.get(key) || !tree.level.has(lower) || !tree.level.has(upper)) continue;
      const line = down(tree, key) ? own : [...own].reverse(), together = gathers(tree, lower), [[x, y], [, end]] = together ? line : [line.at(-1), line.at(-2)];
      if (line[0][1] < line[1][1] && Math.abs(end - y) >= WORDS) found.set(key, [x, together ? y + WORDS / 2 : y - HEAD]);
    }
    return found;
  }

  /** How far up each flat line goes, so that no two of them lie on each other. */
  function tracks(spans) {
    const taken = [];
    return spans.map((span) => {
      let track = 0;
      while (taken.some(([other, two]) => track === other && span[0] <= two[1] && two[0] <= span[1] && span[2] === two[2])) track += 1;
      taken.push([track, span]);
      return track;
    });
  }
  /** True when two pieces of line lie on each other, also only with their ends. */
  function along(one, two) {
    for (const axis of [0, 1]) {
      const other = 1 - axis;
      if (one[0][axis] !== one[1][axis] || one[1][axis] !== two[0][axis] || two[0][axis] !== two[1][axis]) continue;
      const low = Math.max(Math.min(one[0][other], one[1][other]), Math.min(two[0][other], two[1][other]));
      return low <= Math.min(Math.max(one[0][other], one[1][other]), Math.max(two[0][other], two[1][other]));
    }
    return false;
  }

  return { open, fresh, borders, ways, joined, spots };
})();
if (typeof module === "object") module.exports = Tree;
