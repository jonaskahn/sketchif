/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * A plan over time on the page. The first half has the same rules as `plan.py` and draws the same
 * picture as `paint_plan.py`, because the page draws it again for every look and for a task that
 * is late. `plan.test.js` compares both. Days are whole numbers here, counted from 1 January 1970.
 * The second half is what people can press. */
const Plan = (() => {
  "use strict";
  const DAYS = { day: 1, week: 7 }, MONTHS = { month: 1, quarter: 3, year: 12, ten: 120 };

  /* ---------- the calendar ---------- */
  const dayOf = (year, month, day) => Date.UTC(year, month, day) / 864e5;
  const parts = (day) => { const at = new Date(day * 864e5); return { y: at.getUTCFullYear(), m: at.getUTCMonth(), d: at.getUTCDate() }; };
  const dayFrom = (text) => { const [y, m, d] = text.split("-").map(Number); return dayOf(y, m - 1, d); };
  const weekday = (day) => (((day + 3) % 7) + 7) % 7;  // Monday is 0
  /** The same day some time later. Months follow the calendar: a month after 31 January is the last day of February. */
  function later(day, [number, unit]) {
    if (DAYS[unit]) return day + number * DAYS[unit];
    const { y, m, d } = parts(day), months = y * 12 + m + number * MONTHS[unit], year = Math.floor(months / 12), month = months % 12;
    return dayOf(year, month, Math.min(d, parts(dayOf(year, month + 1, 0)).d));
  }

  /** One plan of the data. The script has checked it already. `order` are the rows, each one after
   *  all that it waits for. */
  function read({ name, rows }, order, id = "") {
    const known = (value) => (Array.isArray(value) ? value[0] : value) || null, led = new Set(Object.values(rows).flatMap((one) => one.after || []));
    return { id, name: name || id, rows: new Map(order.map((one) => {
      const own = typeof rows[one] === "string" ? { name: rows[one] } : rows[one], fixed = known(own.on ?? own.from);
      const [, n, unit] = /^(\d+)\s*(day|week|month|year)s?$/.exec(String(own.takes ?? "").trim()) || [], takes = unit ? [Number(n), unit] : null;
      return [one, { id: one, name: own.name || one, by: own.by, part: own.part, after: [...new Set(own.after || [])], leads: led.has(one), fixed: fixed === null ? null : dayFrom(fixed), given: own.on ?? own.from, takes, point: own.on !== undefined && own.on !== null || takes?.[0] === 0 }];
    })) };
  }

  /** Where each row stands. A `late` is [row, [number, unit]]: that row then ends so much later. */
  function placed(plan, ...late) {
    const found = new Map();
    for (const row of plan.rows.values()) {
      const before = row.after.map((id) => found.get(id));
      if (before.some((one) => !one || one.open)) continue;
      const own = row.fixed === null ? [] : [row.fixed], ends = before.map((one) => one.end);
      let place = null;
      if (row.point) {
        const lasts = before.map((one) => one.last), day = own.length && lasts.every((one) => one <= own[0]) ? own[0] : Math.max(...(row.leads ? ends : lasts));
        if (own.length || ends.length) place = { start: day, end: Math.max(day, ...ends), last: day, open: false };
      } else if (own.length || ends.length) {
        const start = Math.max(...ends, ...own), end = row.takes ? later(start, row.takes) : start;
        place = { start, end, last: row.takes ? end - 1 : start, open: !row.takes };
      }
      for (const one of late) if (place && one?.[0] === row.id) place = delayed(row, place, one[1]);
      if (place) found.set(row.id, place);
    }
    return found;
  }
  /** The same row when it ends later. A task keeps its start, and a point moves. */
  function delayed(row, place, takes) {
    if (row.point) { const last = later(place.last, takes); return { ...place, start: last, end: last + place.end - place.last, last }; }
    const end = later(place.end, takes);
    return { ...place, end, last: end - 1 };
  }
  const finish = (where) => Math.max(...[...where.values()].map((one) => one.last));
  const missed = (plan, where) => [...plan.rows.values()].filter((row) => row.fixed !== null && where.has(row.id) && where.get(row.id).start > row.fixed);

  /** How many days a row can be late before the end moves. */
  function room(plan, id, late = null) {
    const where = placed(plan, late), end = finish(where);
    let least = 0, most = end - where.get(id).last;
    while (least < most) {
      const middle = Math.floor((least + most + 1) / 2);
      if (finish(placed(plan, late, [id, [middle, "day"]])) === end) least = middle; else most = middle - 1;
    }
    return least;
  }
  const pair = (one, two) => `${one} > ${two}`;
  /** The longest chain: its rows, and the pairs that lie one after the other. */
  function chain(plan, late = null) {
    const where = placed(plan, late), end = finish(where), tight = new Map();
    for (const [id, row] of plan.rows) if (where.has(id)) tight.set(id, Math.max(room(plan, id, late), row.after.length ? Math.min(...row.after.map((one) => tight.get(one))) : 0));
    const rows = new Set([...where].filter(([, place]) => place.last === end).map(([id]) => id)), pairs = new Set();
    for (const [id, { after }] of [...plan.rows].reverse()) {
      if (!rows.has(id) || !after.length) continue;
      const least = Math.min(...after.map((one) => tight.get(one)));
      for (const one of after) if (tight.get(one) === least) { rows.add(one); pairs.add(pair(one, id)); }
    }
    return { rows, pairs };
  }

  /* ---------- words ---------- */
  const monthOf = (m) => say("plan_months").split(" ")[m], yearWords = (y) => say("plan_year", { y });
  const dayWords = (day, year = true) => { const { y, m, d } = parts(day); return say(year ? "plan_date" : "plan_day", { d, m: monthOf(m), n: m + 1, y }); };
  const spanWords = (row, place) => (row.point || place.open || place.start === place.last ? dayWords(place.last) : say("plan_span", { a: dayWords(place.start, parts(place.start).y !== parts(place.last).y), b: dayWords(place.last) }));
  const lengthWords = ([number, unit]) => say(`time_${unit}`, { n: number });
  /** What happens when one row is late, in short lines: its own end, the others that move, the
   *  dates that nobody can keep any more, and the end of the plan. Without `takes`, only its room. */
  function outcome(plan, id, takes) {
    if (!takes) return { own: "", moves: [], broken: [], end: roomWords(plan, id) };
    const before = placed(plan), after = placed(plan, [id, takes]), row = plan.rows.get(id), met = missed(plan, before), [old, now] = [before, after].map(finish), x = say("late_end");
    const moved = [...after].filter(([one, place]) => one !== id && JSON.stringify(place) !== JSON.stringify(before.get(one))).sort(([, a], [, b]) => a.start - b.start);
    const gap = withoutLength(plan, id), said = old === now ? say("late_end_stays", { x, a: dayWords(old) }) : say("late_end_moves", { x, a: dayWords(now), b: dayWords(old) });
    return {
      own: say(row.point ? "late_point" : "late_ends", { x: row.name, a: dayWords(after.get(id).last), b: dayWords(before.get(id).last) }),
      moves: moved.map(([one, place]) => say("late_moves", { x: plan.rows.get(one).name, a: spanWords(plan.rows.get(one), place), b: spanWords(plan.rows.get(one), before.get(one)) })),
      broken: missed(plan, after).filter((one) => !met.includes(one) && one !== row).map((one) => say("late_missed", { x: one.name, a: dayWords(one.fixed) })),
      end: gap && old === now ? roomWords(plan, id) : room(plan, id) && !gap ? `${said} ${roomWords(plan, id)}` : said,
    };
  }
  /** The first task that waits for this row, near or far, and that nobody gave a length. */
  function withoutLength(plan, id) {
    const waits = new Set([id]);
    for (const row of plan.rows.values()) if (row.after.some((one) => waits.has(one)) && waits.add(row.id) && !row.point && !row.takes) return row;
    return null;
  }
  /** The same lines as the command `late`. */
  const lateWords = (plan, id, takes) => { const { own, moves, broken, end } = outcome(plan, id, takes); return [own, ...moves, ...broken, end]; };
  function roomWords(plan, id) {
    const gap = withoutLength(plan, id);
    if (gap) return say("late_open", { x: gap.name });
    const days = room(plan, id), x = plan.rows.get(id).name;
    return days ? say("late_room", { x, t: lengthWords([days, "day"]) }) : say("late_no_room", { x });
  }

  /* ---------- the picture, the same as in paint_plan.py ---------- */
  const PAD = 16, NAMES = 268, STARTS = 372, ENDS = 470, LEFT = 504, CHART = 780, WIDE = LEFT + CHART + PAD, EDGE = 36;
  const NAME = 15, NAME_LINE = 19, WHO = 12.5, WHO_LINE = 17, NOTE = 13, HEAD = 52, LEAST = 54, AIR = 11, FOOT = 20, CLOSE = 28;
  const BAR = 9, POINT = 8.5, TIP = 7, BESIDE = 8, NEAR = 5, TURN = 20;
  const STEPS = [["day", 1, 22, 14], ["week", 7, 40, 14], ["month", 30.4375, 46, 28], ["quarter", 91.3125, 46, 28], ["year", 365.25, 46, 28], ["ten", 3652.5, 46, 28]];
  const { g } = Shapes, half = (one) => (one.left + one.right) / 2;
  const text = (x, y, size, weight, colour, words, anchor = "start", fit = null) => Shapes.text(x, y, size, weight, colour, words, anchor).replace(">", `${fit ? ` data-fit="${fit[0]} ${g(fit[1])}"` : ""}>`);

  /** Everything below the title: { svg, wide, high }, and where each bar is. `words` has the lines and the order of the
   *  rows, which only the script can measure. With `late` the scale stays, so that people can compare. */
  function chart(plan, words, look, ink, late = null) {
    const old = placed(plan), where = late ? placed(plan, late) : old, { first, step, scale } = axis(old), ends = up(finish(where) + 1, step);
    const wide = Math.max(WIDE, xOf(ends, first, scale) + PAD), { order } = words, rows = new Map();
    const years = new Set([...old.values()].flatMap((one) => [parts(one.start).y, parts(one.last).y])), only = years.size === 1 ? [...years][0] : null;
    const top = Math.max(HEAD, 24 + NAME_LINE * words.title.length), spots = new Map();
    let y = top;
    for (const id of order) {
      const [names, who] = words.rows[id], high = Math.max(LEAST, 2 * AIR + NAME_LINE * names.length + WHO_LINE * who.length);
      rows.set(id, { y, high });
      if (where.has(id)) spots.set(id, spot(plan.rows.get(id), where.get(id), first, scale, y + high / 2));
      y += high;
    }
    const strong = chain(plan, late), ways = arrows(order.filter((id) => spots.has(id)), rows, spots, plan), out = order.map((id, n) => band(n, rows.get(id), wide, look, ink));
    out.push(grid(first, ends, step, scale, top, y, ink));
    for (const tied of [false, true]) for (const [key, points] of ways) if (strong.pairs.has(key) === tied) out.push(arrow(points, tied, look, ink));
    for (const id of order) {
      const row = plan.rows.get(id), at = rows.get(id), was = old.get(id), now = where.get(id), longer = late?.[0] === id && !row.point, moved = now && !longer && (now.start !== was.start || now.end !== was.end || now.last !== was.last);
      out.push(`<g class="row" data-row="${id}"><rect class="press" x="0" y="${g(at.y)}" width="${g(wide)}" height="${g(at.high)}" fill="none" pointer-events="all"/>`,
        said(row, words.rows[id], at, now, was, only, ink), moved ? shape(spot(row, was, first, scale, spots.get(id).y), null, look, ink) : "", now ? shape(spots.get(id), strong.rows.has(id), look, ink) : "",
        // Where a task that is late should have ended.
        longer ? `<path class="cut" d="M${g(spot(row, was, first, scale, 0).right)} ${g(spots.get(id).y - BAR)}V${g(spots.get(id).y + BAR)}" stroke="${ink.page}" stroke-width="2.5"/>` : "", "</g>");
    }
    const { svg, high } = foot(plan, words, late, y, wide, ink);
    return { spots, svg: `${out.join("")}${svg}${heads(words, first, ends, step, scale, top, wide, ink)}`, wide, high };
  }

  function axis(where) {
    const all = [...where.values()], start = Math.min(...all.map((one) => one.start)), last = Math.max(finish(where) + 1, start + 7), wide = CHART / (last - start);
    const step = STEPS.find((one) => one[1] * wide >= one[2]) || STEPS.at(-1), first = down(start, step);
    return { first, step, scale: CHART / (up(last, step) - first) };
  }
  function down(day, [name]) {
    if (name === "day") return day;
    if (name === "week") return day - weekday(day);
    const { y, m } = parts(day);
    return name === "ten" ? dayOf(y - (y % 10), 0, 1) : dayOf(y, Math.floor(m / MONTHS[name]) * MONTHS[name], 1);
  }
  const next = (day, name) => (MONTHS[name] ? later(day, [MONTHS[name], "month"]) : day + DAYS[name]);
  const up = (day, step) => { const start = down(day, step); return start === day ? start : next(start, step[0]); };
  function marks(first, ends, name) {
    const out = [first];
    for (let day = next(first, name); day < ends; day = next(day, name)) out.push(day);
    return out;
  }
  /** Where a day begins, on a whole pixel. `more` is a part of the day. */
  const xOf = (day, first, scale, more = 0) => Math.floor(LEFT + (day - first + more) * scale + 0.5);
  function spot(row, place, first, scale, y) {
    if (row.point) { const middle = xOf(place.last, first, scale, 0.5); return { y, left: middle - POINT, right: middle + POINT, point: true }; }
    const left = xOf(place.start, first, scale);
    return { y, left, right: place.open ? left + 2 * BAR : Math.max(left + BAR, xOf(place.end, first, scale)), point: false, open: place.open };
  }

  const free = (one, x) => x <= one.left - NEAR || x >= one.right + NEAR;
  const into = (end) => (end.point || end.right - end.left < 20 ? half(end) : end.left + BESIDE);
  function arrows(order, rows, spots, plan) {
    const ways = new Map(), taken = new Map(), tracks = new Map();
    order.forEach((id, n) => {
      for (const one of plan.rows.get(id).after) {
        const list = order.slice(order.indexOf(one), n + 1), way = downFrom(list, spots, taken, one, id);
        list.forEach((row, i) => taken.set(row, [...(taken.get(row) || []), [way[i], one, id]]));
        ways.set(pair(one, id), pointsOf(list, way, rows, spots, tracks));
      }
    });
    return ways;
  }
  /** Where the arrow goes down through each of these rows: short, with few turns, and not on the
   *  line of an arrow that has nothing to do with it. */
  function downFrom(list, spots, taken, one, id) {
    const start = spots.get(one), end = spots.get(id), top = into(end), least = start.point ? half(start) : start.left + 4;
    const places = [...new Set([start.right + BESIDE, top, end.left - 14, ...(start.point ? [half(start)] : []), ...(start.right - start.left > 20 ? [start.right - BESIDE] : []),
      ...list.slice(1, -1).flatMap((row) => { const { left, right } = spots.get(row); return [left - 14, left - 20, right + BESIDE]; })])].sort((a, b) => a - b);
    const busy = (row, x) => 60 * (taken.get(row) || []).some(([there, a, b]) => Math.abs(x - there) < 4 && ![a, b].some((name) => name === one || name === id));
    const cost = (row, x) => {
      if (row === list[0]) return x >= least ? Math.abs(x - start.right) + (x <= start.right ? 0 : TURN) + busy(row, x) : null;
      if (row === list.at(-1)) {
        if (x === top || (!end.point && end.left + 6 <= x && x <= end.right - 6)) return Math.abs(x - top) / 2 + busy(row, x);
        return x <= end.left - 12 ? TURN + end.left - x + busy(row, x) : null;
      }
      return free(spots.get(row), x) ? busy(row, x) : null;
    };
    let sums = places.map((x) => cost(list[0], x));
    const from = list.slice(1).map((row) => {
      const back = [], now = places.map((x, n) => {
        const own = cost(row, x);
        let best = null, at = n;
        if (own !== null) places.forEach((there, m) => {
          if (sums[m] === null) return;
          const way = sums[m] + (m === n ? 0 : 2 * TURN + Math.abs(x - there));
          if (best === null || way < best) { best = way; at = m; }
        });
        back.push(at);
        return best === null ? null : best + own;
      });
      sums = now;
      return back;
    });
    let n = -1;
    sums.forEach((sum, m) => { if (sum !== null && (n < 0 || sum < sums[n])) n = m; });
    const out = [places[n]];
    for (const back of from.reverse()) { n = back[n]; out.push(places[n]); }
    return out.reverse();
  }
  function pointsOf(list, way, rows, spots, tracks) {
    const start = spots.get(list[0]), end = spots.get(list.at(-1)), own = start.point ? half(start) : Math.min(way[0], start.right), points = [[own, start.y]], x = way.at(-1);
    if (way[0] !== own) points.push([way[0], start.y]);
    list.slice(1).forEach((row, i) => {
      const [before] = points.at(-1), now = way[i + 1];
      if (now === before) return;
      if (!tracks.has(row)) tracks.set(row, []);
      const y = rows.get(row).y + track(tracks.get(row), before, now);
      points.push([before, y], [now, y]);
    });
    if (x <= end.left - 12) return [...points, [x, end.y], [end.left - 1, end.y]];
    return [...points, [x, end.y - (end.point ? POINT : BAR) - 1]];
  }
  /** Two arrows between the same rows go beside each other. */
  function track(used, a, b) {
    const low = Math.min(a, b), high = Math.max(a, b), ways = [0, 5, -5, 9, -9];
    const far = ways.find((one) => !used.some(([at, left, right]) => one === at && low < right + 6 && left - 6 < high)) ?? ways.at(-1);
    used.push([far, low, high]);
    return far;
  }

  function arrow(points, strong, look, ink) {
    const [colour, wide] = strong ? [ink.signal, 2] : [ink.line, 1.25], [[a, b], [x, y]] = points.slice(-2), across = Math.sign(x - a), low = Math.sign(y - b);
    const neck = [x - TIP * across, y - TIP * low], way = Shapes.bent([...points.slice(0, -1), neck], Math.min(look.bend, 7)), side = TIP * 0.57;
    const tip = `M${g(x)} ${g(y)}L${g(neck[0] + side * low)} ${g(neck[1] + side * across)}L${g(neck[0] - side * low)} ${g(neck[1] - side * across)}Z`;
    const under = strong && ink.case ? `<path d="${way}" fill="none" stroke="${ink.case}" stroke-width="${g(wide + 2)}"/>` : "";
    return `<g class="tie${strong ? " strong" : ""}">${under}<path d="${way}" fill="none" stroke="${colour}" stroke-width="${g(wide)}"/><path d="${tip}" fill="${colour}"/></g>`;
  }
  /** A bar or a point. `strong` is null for an old place. */
  function shape(one, strong, look, ink) {
    const { y, left, right } = one, m = half(one);
    const way = one.point ? `M${g(m)} ${g(y - POINT)}L${g(m + POINT)} ${g(y)}L${g(m)} ${g(y + POINT)}L${g(m - POINT)} ${g(y)}Z` : Shapes.outline({ x: left, y: y - BAR, w: right - left, h: 2 * BAR }, Math.min(look.corner, look.shape === "round" ? BAR : BAR / 2), look.shape);
    if (strong === null) return `<path class="was" d="${way}" fill="none" stroke="${ink.quiet}" stroke-width="1" stroke-dasharray="3 3"/>`;
    const [fill, edge] = strong ? [ink.signal, ink.case || ink.signal] : [ink.box, ink.line];
    return `<path class="${one.point ? "point" : "bar"}" d="${way}" fill="${fill}" stroke="${edge}" stroke-width="1.5"${one.open ? ' stroke-dasharray="3 3"' : ""}/>`;
  }
  function said(row, [names, who], { y, high }, place, was, only, ink) {
    const days = (one) => [one ? one.start : null, one && !one.open ? one.last : null].slice(0, row.point ? 1 : 2), now = days(place), before = days(was);
    const at = y + (high - NAME_LINE * names.length - WHO_LINE * who.length) / 2, low = at + NAME_LINE * names.length, middle = y + high / 2 + 4.5;
    return names.map((line, n) => text(PAD, at + 14.5 + NAME_LINE * n, NAME, 600, ink.ink, line, "start", ["name", NAMES - PAD])).join("")
      + who.map((line, n) => text(PAD, low + 12.5 + WHO_LINE * n, WHO, 400, ink.quiet, line, "start", ["who", NAMES - PAD])).join("")
      + now.map((day, n) => text([STARTS, ENDS][n], middle, 13, day === before[n] ? 400 : 700, day === null ? ink.quiet : ink.ink, day === null ? say("plan_open") : dayWords(day, parts(day).y !== only), "end", ["day", 88])).join("");
  }
  function band(n, { y, high }, wide, look, ink) {
    if (look.ground === "fill") return n % 2 ? `<rect class="band" x="0" y="${g(y)}" width="${g(wide)}" height="${g(high)}" rx="10" fill="${ink.zone}"/>` : "";
    return Shapes.rule(look) && `<path d="M0 ${g(y)}H${g(wide)}" fill="none"${Shapes.rule(look)}/>`;
  }
  function grid(first, ends, step, scale, top, bottom, ink) {
    // For a few weeks, a line for each week is enough.
    const days = new Set([first, ends, ...(step[0] === "day" ? marks(first + ((7 - weekday(first)) % 7), ends, "week") : marks(first, ends, step[0]))]);
    return `<path class="grid" d="${[...days].sort((a, b) => a - b).map((day) => `M${g(xOf(day, first, scale))} ${g(top)}V${g(bottom)}`).join("")}" fill="none" stroke="${ink.rim}" stroke-width="1" stroke-opacity="0.45"/>`;
  }
  /** The dates above. They stay in sight. */
  function heads(words, first, ends, step, scale, top, wide, ink) {
    const low = top - 14, own = marks(first, ends, step[0]), many = words.title.length, finer = STEPS[STEPS.indexOf(step) - 1];
    const mark = (day, name) => { const { y, m, d } = parts(day), one = name === "day"; return text(xOf(day, first, scale, one ? 0.5 : 0), low, WHO, 400, ink.quiet, ["year", "ten"].includes(name) ? y : ["month", "quarter"].includes(name) ? monthOf(m) : d, one ? "middle" : "start"); };
    let out = `<g class="heads" data-top="0" data-high="${g(top)}"><rect class="stuck" x="${-EDGE}" y="${-EDGE}" width="${g(wide + 2 * EDGE)}" height="${g(top + EDGE)}" fill="${ink.page}" opacity="0"/>`
      + (many ? `<g class="page-only">${words.title.map((line, n) => text(PAD, low - NAME_LINE * (many - 1 - n), NAME, 700, ink.ink, line, "start", ["head", NAMES - PAD])).join("")}</g>` : "")
      + text(STARTS, low, WHO, 400, ink.quiet, say("plan_starts"), "end") + text(ENDS, low, WHO, 400, ink.quiet, say("plan_ends"), "end");
    if (!["year", "ten"].includes(step[0])) out += bigger(first, ends, DAYS[step[0]] ? "month" : "year", scale, low - 20, ink);
    out += own.map((day) => mark(day, step[0])).join("");
    if (finer && finer[1] * scale >= finer[3]) {
      const [name] = finer, there = own.map((day) => xOf(day, first, scale));
      out += `<g class="closer" opacity="0">${marks(name === "week" ? down(first, finer) : first, ends, name).filter((day) => day > first && there.every((x) => Math.abs(xOf(day, first, scale) - x) >= CLOSE)).map((day) => mark(day, name)).join("")}</g>`;
    }
    return `${out}</g>`;
  }
  /** The month or the year above the steps. The first one stays away when the next one is near, and
   *  the last one when the days end there. */
  function bigger(first, ends, name, scale, y, ink) {
    const need = name === "month" ? 70 : 40, at = parts(first), start = name === "month" ? dayOf(at.y, at.m, 1) : dayOf(at.y, 0, 1);
    let days = [first, ...marks(start, ends, name).slice(1)];
    if (days.length > 1 && xOf(days[1], first, scale) - LEFT < need) days = days.slice(1);
    return days.filter((day) => (ends - day) * scale >= need * 0.7).map((day) => { const { y: year, m } = parts(day); return text(xOf(day, first, scale), y, WHO, 700, ink.ink, name === "month" ? say("plan_month", { m: monthOf(m), n: m + 1, y: year }) : yearWords(year)); }).join("");
  }
  function foot(plan, words, late, y, wide, ink) {
    const lines = [...words.note, ...words.ask].map((line) => [line, 400, ink.quiet]);
    if (late) lines.unshift([say("plan_late", { x: plan.rows.get(late[0]).name, t: lengthWords(late[1]) }), 600, ink.ink]);
    const out = lines.map(([line, weight, colour], n) => text(PAD, y + 38 + FOOT * n, NOTE, weight, colour, line, "start", ["note", WIDE - 2 * PAD]));
    if (words.ask.length) out.push(`<g class="page-only">${out.pop()}</g>`);
    return { svg: `<path d="M0 ${g(y + 12)}H${g(wide)}" stroke="${ink.rim}" stroke-width="1.5"/>${out.join("")}`, high: y + 38 + FOOT * (lines.length - 1) + 8 };
  }

  /** The whole picture, after somebody changed the drawing in the page. Nobody changes the rows there. So `old` has the
   *  lines that the script measured and the words for people who can't see it, and only the names are new. */
  function paint(drawing, id, old) {
    const plan = read(drawing.source.plans[id], old.words.order, id), look = Paint.bare(), name = say("draw_view", { x: plan.name, y: say("draw_view_plan") }), rows = {};
    for (const [one, [lines]] of Object.entries(old.words.rows)) {
      const row = plan.rows.get(one), who = row.by ? (drawing.parts.get(row.by) || drawing.groups.get(row.by)).name : "", long = row.takes?.[0] ? lengthWords(row.takes) : "", both = who && long ? say("plan_who", { a: who, b: long }) : who || long;
      rows[one] = [lines, both ? Text.wrap(both, WHO, NAMES - PAD) : []];
    }
    const words = { ...old.words, rows, note: Text.wrap(say.sentences([say("plan_chain"), say("plan_last"), Steps.timesFrom(drawing.times)]), NOTE, WIDE - 2 * PAD) }, { svg, wide, high } = chart(plan, words, look, Paint.ink);
    const frame = Place.box(-EDGE, -EDGE, wide + 2 * EDGE, high + 2 * EDGE), [head, above] = Paint.title(drawing.title, name, frame, look), full = Place.box(frame.x, frame.y - above, frame.w, frame.h + above);
    return `${Paint.start(frame, full, look, `plan-${id}`, name, old.said, [])}<g class="title" display="none"${Paint.again(drawing.title, name, frame)}>${head}</g><g class="plan" data-words='${Shapes.safe(JSON.stringify(words))}'>${svg}</g></svg>`;
  }

  /* ---------- on the page ---------- */
  const seen = new WeakMap();  // for each sheet: its lines, the row that is open, and how late it is
  const make = (tag, { textContent, ...props } = {}, ...children) => { const node = Object.assign(document.createElement(tag), textContent === undefined ? {} : { textContent: say.whole(textContent) }, props); node.append(...children.flat().filter(Boolean)); return node; };
  const press = (words, icon, action, props = {}) => Buttons.set(make("button", { type: "button", onclick: action, ...props }), words, icon);

  /** Draw the plan again in the look of the page, with what is late now. */
  function ground({ svg, look, source, ink }) {
    const all = svg.querySelector("g.plan");
    if (!seen.has(svg)) { seen.set(svg, { words: JSON.parse(all.dataset.words), late: null, chosen: null }); delete all.dataset.words; }
    const now = seen.get(svg), id = svg.parentNode.dataset.item, plan = now.plan = read(source.plans[id], now.words.order, id), { svg: drawn, wide, high, spots } = chart(plan, now.words, look, ink, now.late);
    all.innerHTML = drawn;
    now.spots = spots;
    for (const row of all.querySelectorAll(".row")) {
      row.setAttribute("tabindex", "0"); row.setAttribute("role", "button"); row.setAttribute("aria-label", plan.rows.get(row.dataset.row).name);
      row.classList.toggle("picked", row.dataset.row === now.chosen);
    }
    // A plan that got longer needs more paper.
    const [x, y] = svg.dataset.full.split(" ").map(Number), full = { x, y, width: wide + 2 * EDGE, height: high + EDGE - y };
    svg.dataset.full = Object.values(full).join(" ");
    for (const page of svg.querySelectorAll(":scope > :is(.page, .paper)")) for (const [name, value] of Object.entries(full)) page.setAttribute(name, value);
  }

  /** What people can do in a plan: open a row, and ask what moves when it's late. */
  function open(svg, app) {
    const now = seen.get(svg), life = new AbortController(), { $, camera } = app, calm = matchMedia("(prefers-reduced-motion: reduce)");
    const on = (node, name, action, more) => node.addEventListener(name, action, { signal: life.signal, ...more });
    const where = placed(now.plan), long = finish(where) - Math.min(...[...where.values()].map((one) => one.start));
    let many = "", unit = long < 60 ? "day" : long < 400 ? "week" : "month";

    function draw() {
      const before = now.spots, focus = document.activeElement?.dataset?.row, full = svg.dataset.full, all = app.whole(), at = camera.now, { taken } = camera;
      Wear.wear(svg, app.look, app.source, { unknown: say("unknown") });
      if (focus) svg.querySelector(`[data-row="${focus}"]`)?.focus({ preventScroll: true });
      if (svg.dataset.full !== full) { app.hooks.seen(svg, "plan"); if (!all) { camera.go(at, true); if (taken) camera.byHand(); } }
      camera.draw();
      if (calm.matches) return;
      const how = { duration: 380, easing: "cubic-bezier(.3, 0, .2, 1)" };
      for (const [id, spot] of now.spots) {
        const far = (before.get(id).left - spot.left) * Mirror.side;
        if (far) svg.querySelector(`[data-row="${id}"] > :is(.bar, .point)`).animate?.([{ transform: `translateX(${far}px)` }, { transform: "none" }], how);
      }
      svg.querySelectorAll(".tie").forEach((node) => node.animate?.([{ opacity: 0 }, { opacity: 1 }], how));
    }
    const late = (takes) => { const old = JSON.stringify(now.late); now.late = takes; if (JSON.stringify(takes) !== old) draw(); };

    function choose(id) {
      if (now.chosen === id) return close();
      if (now.chosen === null) app.drawing.choose(null, true);
      now.chosen = id; many = "";
      late(null); show();
    }
    function close() {
      if (now.chosen === null) return;
      now.chosen = null;
      late(null); pick();
      app.keeping(() => app.drawing.panel());
    }
    const pick = () => svg.querySelectorAll(".row").forEach((row) => row.classList.toggle("picked", row.dataset.row === now.chosen));

    /** A date with the place where it comes from. */
    function dated(row, words) {
      const from = Array.isArray(row.given) && row.given[1], line = from && app.source.checked?.[`${from}\n${row.given[0]}`];
      return make("dd", { textContent: words }, from && make("small", { textContent: line ? say("found_in", { x: from.replace(/:\d+(-\d+)?$/, ""), n: line }) : say("from", { x: from }) }));
    }
    function show() {
      pick();
      const { plan, chosen } = now, row = plan.rows.get(chosen), place = placed(plan).get(chosen), nameOf = (id) => { const one = app.source.parts[id] ?? app.source.groups?.[id]; return one?.name || (typeof one === "string" ? one : id); };
      const term = (key, ...rest) => [make("dt", { textContent: say(key) }), ...rest], known = (day) => (day === undefined ? say("plan_open") : dayWords(day));
      const first = known(place?.start), after = [...plan.rows.values()].filter((one) => one.after.includes(chosen));
      const list = (key, ids) => ids.length > 0 && [make("h3", { textContent: say(key) }), make("ul", {}, ids.map((id) => make("li", {}, press(plan.rows.get(id).name, key === "plan_next" ? "to" : "from", () => choose(id)))))];
      $("panel").replaceChildren(press(say("close"), "close", close, { className: "close" }), make("section", {},
        make("h2", { textContent: row.name }), row.by && make("p", { className: "kind", textContent: nameOf(row.by) }),
        make("dl", {}, row.point ? term("plan_on", dated(row, first)) : [...term("plan_starts", dated(row, first)), ...term("plan_ends", make("dd", { textContent: known(place && !place.open ? place.last : undefined) })), ...term("plan_takes", make("dd", { textContent: row.takes ? lengthWords(row.takes) : say("plan_open") }))]),
        place && !place.open && ask(row),
        list("plan_waits", row.after), list("plan_next", after.map((one) => one.id)),
        row.part && press(say("plan_map", { x: nameOf(row.part) }), "map", () => { app.drawing.see("map"); app.drawing.choose(row.part); }, { className: "main" })));
      if (!document.body.classList.contains("open")) app.keeping(() => document.body.classList.add("open"));
    }

    /** "What if this is late?": a number, a unit, and the answer. The bars move with it. */
    function ask(row) {
      const answer = make("p"), back = press(say("late_back"), "undo", () => { field.value = many = ""; tell(); }), units = [["day", "late_day", "days"], ["week", "late_week", "weeks"], ["month", "late_month", "months"]];
      const field = make("input", { type: "number", min: 0, max: 99, step: 1, placeholder: "0", value: many, ariaLabel: say("late_how") });
      const buttons = units.map(([one, words, icon]) => press(say(words), icon, () => { unit = one; tell(); }));
      const tell = () => {
        const number = Math.min(99, Math.max(0, Math.floor(Number(field.value) || 0)));
        many = number ? String(number) : "";
        buttons.forEach((button, n) => button.setAttribute("aria-pressed", String(units[n][0] === unit)));
        late(number ? [row.id, [number, unit]] : null);
        const { own, broken, end } = outcome(now.plan, row.id, now.late?.[1]);
        answer.textContent = say.sentences([own, ...broken, end]);
        back.hidden = !number;
      };
      field.addEventListener("change", tell); field.addEventListener("input", tell);
      const box = make("div", { className: "late" }, field, make("div", { className: "choose", role: "group", ariaLabel: say("late_how") }, buttons));
      Controls.number(field).call(say("less"), say("more"), say("late_how"));
      tell();
      return [make("h3", { textContent: say("late") }), box, answer, back];
    }

    on(svg, "click", (event) => { const row = event.target.closest(".row"); if (row) choose(row.dataset.row); else close(); });
    on(svg, "keydown", (event) => { const row = event.target.closest?.(".row"); if (row && (event.key === "Enter" || event.key === " ")) { event.preventDefault(); event.stopPropagation(); choose(row.dataset.row); } });
    on(window, "keydown", (event) => { if (event.key === "Escape" && now.chosen !== null) { event.stopPropagation(); close(); } }, { capture: true });
    return () => {
      life.abort();
      if (now.chosen === null) return;
      now.chosen = now.late = null;
      Wear.wear(svg, app.look, app.source, { unknown: say("unknown") });
      document.body.classList.remove("open");
    };
  }

  Views.add("plan", { ground, open });

  /** The words that only the script knows: the names of the rows in lines. A new picture needs them again. */
  const wordsOf = (svg) => seen.get(svg)?.words || JSON.parse(svg.querySelector("g.plan").dataset.words);

  return { wordsOf, read, placed, later, finish, chain, room, chart, paint, lateWords, dayFrom };
})();
if (typeof module === "object") module.exports = Plan;
