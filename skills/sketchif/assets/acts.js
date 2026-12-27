/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Everything that people do in the editor, without any picture. In goes the data, and out comes a
 * change in the form that the script takes, too. Every answer is data that the script accepts: no box
 * lies on another one, no group on a stranger, and nothing points to something that is gone. */
const Acts = (() => {
  "use strict";
  const { copy, plain, kindOf, waysOf } = Change, { UNIT, snap } = Place;
  const DEEPEST = 2, BESIDE = 48, YOU = "you", SAID = "you said", PART = /^[a-z0-9][a-z0-9_-]*$/;
  const FIELDS = { parts: ["name", "kind", "is", "outside", "icon", "size", "colour"], groups: ["name"], links: ["name", "answer", "waits", "enters", "leaves"] };
  const STILL = ["link", "turn", "title", "look", "choose", "rider", "dye", "wear", "pack", "source", "run", "step", "step set", "step move"];
  const PLACED = ["move", "align", "spread", "tidy"];
  const USUAL = { is: "work", outside: false, waits: true };

  /** Something can't be done. `key` is the line that says why. */
  class No extends Error { constructor(key, values = {}) { super(key); this.said = { key, ...values }; } }

  /**
   * Do one thing. `path` is the way down to the open drawing, like ["sched", "filter"], and `picked`
   * has lists of ids: { parts, groups, links, steps }. The answer has the new `data`, the change
   * (`patch`), the change that undoes it (`back`), what is picked now, and what to say: the key of a
   * line and its values. When nothing changes, `patch` is null and `data` is the old one.
   */
  function run(name, data, path = [], picked = {}, more = {}) {
    const old = { parts: [], groups: [], links: [], steps: [], ...picked }, next = copy(data);
    try {
      const level = new Level(next, path), known = level.source && !STILL.includes(name) ? level.known() : null, tree = grown(level), done = ACTS[name](level, old, more) || {};
      if (known) mend(new Level(next, path), known);
      if (tree && !PLACED.includes(name)) regrow(new Level(next, path), tree, known);
      sweepTables(data, next);
      const wish = Change.between(data, next);
      if (!wish) return { data, patch: null, back: null, picked: old, said: done.said || null };
      const after = Change.apply(data, wish), patch = Change.between(data, after);
      const seen = new Set(Guard.find(data).map((one) => one.path)), secret = Guard.find(patch).find((one) => !seen.has(one.path));
      if (secret) throw new No("edit_secret", { x: secret.path });
      const said = typeof done.said === "function" ? done.said(new Level(after, path)) : done.said;
      return { data: after, patch, back: Change.between(after, data), picked: { parts: [], groups: [], links: [], steps: [], ...(done.picked || picked) }, said: said || null };
    } catch (error) {
      if (!(error instanceof No)) throw error;
      return { data, patch: null, back: null, picked: old, said: error.said, no: true };
    }
  }

  /** A border is never narrower than its name. So when the first part of a group goes, the border can
   *  reach a stranger. Then the whole group steps aside. */
  function mend(level, known) {
    if (!level.source) return;
    for (const clash of [...level.known()].filter((one) => !known.has(one) && one.startsWith("on") && one.includes("group "))) {
      const group = clash.split("group ").at(-1);
      try { level.settle(level.members(group), known); } catch (error) { if (!(error instanceof No)) throw error; }
    }
  }

  /** A tree grows again after each edit, as long as nobody moved a box in it: then it stands where the script
   *  would put it. This is how far it is from there: [dx, dy], `true` when somebody moved a box, or null for no tree. */
  function grown({ source }) {
    if (source?.shape !== "tree") return null;
    const all = Sheet.fresh(Sheet.open(source)), ways = [...all || []].map(([id, one]) => [snap(source.places?.[id]?.[0]) - one.x, snap(source.places?.[id]?.[1]) - one.y]);
    return all && ways.every(([x, y]) => x === ways[0][0] && y === ways[0][1]) ? ways[0] : true;
  }
  function regrow(level, tree, known) {
    if (!level.source) return;
    const stand = (by) => { const all = Sheet.fresh(Sheet.open(level.source)); for (const [id, one] of all || []) level.places[id] = [one.x + by[0], one.y + by[1]]; return Boolean(all); };
    if (tree !== true && stand(tree)) return;
    // A longer name makes a whole row of a tree wider. When nobody finds room then, the tree stands new.
    const before = known || new Set(), fresh = () => [...level.known()].filter((one) => !before.has(one) && one.startsWith("on"));
    for (let turn = 0; turn < 3 && fresh().length; turn += 1) for (const clash of fresh()) {
      const [, one, two] = clash.split(" "), ids = one === "group" || two === "group" ? level.members(clash.split("group ").at(-1)) : [two];
      try { level.settle(ids, before); } catch (error) { if (!(error instanceof No)) throw error; }
    }
    if (fresh().length) stand([0, 0]);
  }

  /** An empty table that wasn't there before isn't worth writing. */
  function sweepTables(before, after) {
    const clean = (was, now) => { for (const key of ["groups", "links", "runs", "places", "inner"]) if (now[key] && !Object.keys(now[key]).length && !was?.[key]) delete now[key]; };
    for (const [id, one] of Object.entries(after.inner || {})) clean(before.inner?.[id], one);
    clean(before, after);
  }

  const full = (value) => (typeof value === "string" ? { name: value } : { ...value });
  const ends = (key) => Change.LINK.exec(key).slice(1, 3);

  /** One drawing of the data, as something to change: the big one, or one inside. */
  class Level {
    constructor(data, path) {
      this.data = data; this.path = path; this.holder = null; this.source = data;
      for (const id of path) {
        if (!this.source?.parts?.[id]) throw new No("edit_not_there");
        this.holder = { level: this.source, id };
        this.source = data.inner?.[this.source.parts[id].inside] || null;
      }
    }
    /** A box without a drawing inside gets one with its first part. */
    begin() {
      if (this.source) return;
      if (this.path.length > DEEPEST) throw new No("edit_deepest");
      const { level, id } = this.holder, inner = this.data.inner ||= {}, key = freeId(inner, id);
      this.source = inner[key] = { parts: {}, links: {}, places: {}, sizes: Place.SIZES };
      level.parts[id] = { ...full(level.parts[id]), inside: key };
    }
    get parts() { return this.source.parts; }
    get groups() { return this.source.groups ||= {}; }
    get links() { return this.source.links ||= {}; }
    get runs() { return this.source.runs ||= {}; }
    get places() { return this.source.places ||= {}; }

    part(id) { return full(this.parts[id]); }
    /** Write an entry. Usual values and empty ones aren't written, and only a name is a plain name. */
    put(table, id, entry) {
      const was = this[table][id], out = Object.fromEntries(Object.entries(entry).filter(([key, value]) => value !== undefined && value !== null && (key === "name" || value !== "") && value !== USUAL[key]));
      this[table][id] = (typeof was !== "object" || !Object.keys(was).length) && Object.keys(out).join() === "name" ? out.name : out;
    }
    change(table, id, fields) { this.put(table, id, { ...full(this[table][id]), ...fields }); }

    upOf(group) { return full(this.groups[group]).in; }
    around(group) { const out = []; for (let id = group; id; id = this.upOf(id)) out.push(id); return out; }
    family(group) { return [group, ...Object.keys(this.groups).filter((id) => this.upOf(id) === group).flatMap((id) => this.family(id))]; }
    members(group) { const all = new Set(this.family(group)); return Object.keys(this.parts).filter((id) => all.has(this.part(id).in)); }
    /** Groups that lost their last part go away, with all in them. A group that was empty before stays. */
    sweep(before) { for (const id of before) if (this.groups[id] && !this.members(id).length) for (const one of this.family(id)) delete this.groups[one]; }
    get filled() { return Object.keys(this.groups).filter((id) => this.members(id).length); }

    sheet() { const drawing = Sheet.open(this.source), boxes = Sheet.boxes(drawing); return { drawing, boxes, borders: Sheet.borders(drawing, boxes) }; }
    known() { const { drawing, boxes } = this.sheet(); return Sheet.clashes(drawing, boxes); }
    shift(ids, dx, dy) { for (const id of ids) { const [x, y] = this.places[id]; this.places[id] = [snap(x) + dx, snap(y) + dy, YOU]; } }
    /** Bring some parts to the nearest free place, all together. True when they had to move. */
    settle(ids, known, from) {
      const { drawing, boxes } = this.sheet(), by = Sheet.free(drawing, boxes, ids, { known, from });
      if (!by) throw new No("edit_no_room");
      if (by[0] || by[1]) this.shift(ids, ...by);
      return Boolean(by[0] - (from?.[0] || 0) || by[1] - (from?.[1] || 0));
    }
    /** The smallest group at a point. The groups in `skip` don't count. */
    home({ borders }, point, skip) { return home(borders, point, skip); }
  }
  const home = (borders, [x, y], skip = []) => [...borders].filter(([id, one]) => !skip.includes(id) && x > one.x - BESIDE && x < one.right + BESIDE && y > one.y - BESIDE && y < one.bottom + BESIDE).at(-1)?.[0];

  const freeId = (table, word) => { let id = word; for (let n = 2; id in table; n += 1) id = `${word}${n}`; return id; };
  /** An id from a name, as an agent would write it. It never changes again. */
  function idFrom(name, otherwise) {
    const id = (name || "").normalize("NFD").toLowerCase().replace(/[^a-z0-9\s_-]/g, "").trim().replace(/[\s_-]+/g, "-").slice(0, 24).replace(/^-|-$/g, "");
    return PART.test(id) && /^[a-z]/.test(id) ? id : otherwise;
  }
  const freeLink = (links, start, end) => { let key = `${start} > ${end}`; for (let n = 2; key in links; n += 1) key = `${start} > ${end} #${n}`; return key; };

  /** What moves as one: whole groups, and the parts that are left. Every part of a group is the group. */
  function units(level, { parts, groups }) {
    const whole = (ids) => level.filled.filter((id) => level.members(id).every((one) => ids.includes(one)));
    const all = new Set([...groups, ...(parts.length > 1 ? whole(parts) : [])]), tops = [...all].filter((id) => !level.around(level.upOf(id)).some((up) => all.has(up)));
    const taken = new Set(tops.flatMap((id) => level.members(id)));
    return [...tops.map((id) => ({ group: id, ids: level.members(id), up: level.upOf(id) })),
      ...parts.filter((id) => !taken.has(id)).map((id) => ({ part: id, ids: [id], up: level.part(id).in }))].filter((unit) => unit.ids.length);
  }
  const idsOf = (list) => [...new Set(list.flatMap((unit) => unit.ids))];
  const picks = (list) => ({ parts: list.filter((unit) => unit.part).map((unit) => unit.part), groups: list.filter((unit) => unit.group).map((unit) => unit.group) });
  const some = (list) => { if (!list.length) throw new No("edit_pick_first"); return list; };
  const nameOf = (level, unit) => (unit.group ? full(level.groups[unit.group]).name || unit.group : level.part(unit.part).name || unit.part);
  const put = (level, unit, up) => level.change(unit.group ? "groups" : "parts", unit.group || unit.part, { in: up });
  /** The nearest group that holds all of these. */
  const common = (level, list) => { const ways = list.map((unit) => level.around(unit.up)); return ways[0].find((id) => ways.every((way) => way.includes(id))); };

  /* ---------- parts, groups and arrows ---------- */

  /** A new part at a point, in the group that is there. With `from`, an arrow leads to it. */
  function add(level, _, { name = "", at = [0, 0], from, ...fields }) {
    level.begin();
    const known = level.known(), id = freeId(level.parts, idFrom(name, "part")), group = "in" in fields ? fields.in : level.home(level.sheet(), at);
    level.put("parts", id, { name: name || id, kind: fields.kind, is: fields.is, outside: fields.outside, icon: fields.icon, in: group });
    const [w, h] = Sheet.size(Sheet.open(level.source), id);
    level.places[id] = [snap(at[0] - w / 2), snap(at[1] - h / 2), YOU];
    if (from) level.links[freeLink(level.links, from, id)] = "";
    level.settle([id], known);
    return { picked: { parts: [id] } };
  }

  /** New values for one part, group or arrow. An empty one goes back to what is usual. */
  function set(level, { parts, groups, links }, fields) {
    const [table, id] = parts.length ? ["parts", parts[0]] : groups.length ? ["groups", groups[0]] : ["links", links[0]];
    if (!id || !(id in level[table])) throw new No("edit_pick_first");
    const mine = Object.fromEntries(Object.entries(fields).filter(([key]) => FIELDS[table].includes(key))), known = level.known();
    if (table !== "links" && "name" in mine && !mine.name) throw new No("edit_needs_name");
    for (const [door, end] of [["leaves", 0], ["enters", 1]]) {
      if (!mine[door]) continue;
      const inside = level.data.inner?.[level.part(ends(id)[end]).inside];
      if (!inside?.parts[mine[door]]) throw new No("edit_not_there");
    }
    level.change(table, id, mine);
    if (table !== "links") level.settle(table === "groups" ? level.members(id) : [id], known);
    return {};
  }

  /** Take things away, with all that belongs to them. The last part inside takes its drawing along. */
  function remove(level, picked) {
    const list = units(level, picked), ids = idsOf(list), before = level.filled, { length } = stepsOf(level);
    const others = picked.links.filter((key) => key in level.links), steps = picked.steps.map((at) => stepAt(level, at));
    some([...ids, ...others, ...steps]);
    if (ids.length === Object.keys(level.parts).length) {
      if (!level.holder) throw new No("edit_last_part");
      const inside = level.holder.level.parts[level.holder.id].inside, name = full(level.holder.level.parts[level.holder.id]).name;
      for (const one of [level.data, ...Object.values(level.data.inner)]) for (const [id, held] of Object.entries(Change.holds(one))) if (held === inside) empty(one, id);
      return { picked: {}, said: { key: "edit_empty", x: name } };
    }
    const what = list.length === 1 ? { key: "edit_gone", x: nameOf(level, list[0]) } : list.length ? { key: "edit_gone_many", n: ids.length }
      : others.length ? { key: "edit_gone_links", n: others.length } : { key: "edit_gone_steps", n: steps.length };
    for (const { list: all, step } of steps) all.splice(all.indexOf(step), 1);
    tidyRuns(level);
    for (const key of others) delete level.links[key];
    for (const id of ids) { delete level.parts[id]; delete level.places[id]; }
    level.sweep(before);
    return { picked: {}, said: (after) => ({ ...what, steps: length - steps.length - stepsOf(after).length }) };
  }

  function link(level, _, { from, to, name = "" }) {
    if (!(from in level.parts) || !(to in level.parts)) throw new No("edit_not_there");
    if (from === to) throw new No("edit_same_part");
    const key = freeLink(level.links, from, to);
    level.links[key] = name;
    return { picked: { links: [key] } };
  }

  /** An arrow goes the other way, and the steps on it go that way, too. An answer stays an answer. */
  function turn(level, { links: [key] }) {
    if (!(key in level.links)) throw new No("edit_pick_first");
    const { enters, leaves, ...entry } = full(level.links[key]), [start, end] = ends(key);
    delete level.links[key];
    const now = freeLink(level.links, end, start);
    level.put("links", now, { ...entry, enters: leaves, leaves: enters });
    rekey(level, new Map([[key, now]]));
    return { picked: { links: [now] } };
  }

  /** A group around things. Whole groups stay whole, and the new one stands where all of them are. */
  function group(level, picked, { name = "" }) {
    const list = some(units(level, picked)), known = level.known(), before = level.filled, up = common(level, list), id = freeId(level.groups, idFrom(name, "group"));
    level.groups[id] = up ? { name: name || id, in: up } : name || id;
    for (const unit of list) put(level, unit, id);
    level.sweep(before);
    level.settle(idsOf(list), known);
    return { picked: { groups: [id] } };
  }

  /** The border goes, and what was in it stays, in the group around. */
  function ungroup(level, { groups }) {
    const parts = some(groups).flatMap((id) => level.members(id));
    for (const id of groups) {
      const up = level.upOf(id);
      for (const one of Object.keys(level.groups)) if (level.upOf(one) === id) level.change("groups", one, { in: up });
      for (const one of Object.keys(level.parts)) if (level.part(one).in === id) level.change("parts", one, { in: up });
      delete level.groups[id];
    }
    return { picked: { parts } };
  }

  /** Put things into another group, at its nearest free side. */
  function into(level, picked, { group: home }) {
    if (!(home in level.groups)) throw new No("edit_not_there");
    return belong(level, some(units(level, picked)), home);
  }
  function out(level, picked) {
    const list = some(units(level, picked)), inside = common(level, list);
    if (!inside) throw new No("edit_no_group");
    return belong(level, list, level.upOf(inside));
  }
  function belong(level, list, home) {
    if (home && list.some((unit) => unit.group && level.around(home).includes(unit.group))) throw new No("edit_itself");
    if (list.every((unit) => unit.up === home)) return { said: { key: "edit_there_already" } };
    const known = level.known(), { boxes, borders } = level.sheet(), before = level.filled, ids = idsOf(list), to = home && borders.get(home);
    const one = Place.around(list.map((unit) => (unit.group ? borders.get(unit.group) : boxes.get(unit.part))));
    const within = to && one.x > to.x && one.right < to.right && one.y > to.y && one.bottom < to.bottom;
    const sides = !to || within ? [[0, 0]] : [[to.x + 24 - one.x, to.bottom + 24 - one.y], [to.right + 24 - one.x, to.y + 36 - one.y], [to.x + 24 - one.x, to.y - 24 - one.bottom], [to.x - 24 - one.right, to.y + 36 - one.y]];
    for (const unit of list) put(level, unit, home);
    level.sweep(before);
    const { drawing, boxes: now } = level.sheet();
    // The side that makes the group grow least.
    const ways = sides.map((from) => Sheet.free(drawing, now, ids, { from: from.map(snap), known })).filter(Boolean).map((by) => {
      const moved = new Map([...now].map(([id, box]) => [id, ids.includes(id) ? Place.shift(box, ...by) : box])), border = home && Sheet.borders(drawing, moved).get(home);
      return { by, cost: border ? border.w * border.h : Math.abs(by[0]) + Math.abs(by[1]) };
    }).sort((a, b) => a.cost - b.cost);
    if (!ways.length) throw new No("edit_no_room");
    if (ways[0].by.some(Boolean)) level.shift(ids, ...ways[0].by);
    return { picked: picks(list), said: list.length > 1 ? null : { key: home ? "edit_into" : "edit_alone", x: nameOf(level, list[0]), y: home && nameOf(level, { group: home }) } };
  }

  /* ---------- places ---------- */

  /** Move things. One part or one group that lands in another group belongs to it from now on. */
  function move(level, picked, { dx = 0, dy = 0 }) {
    const list = some(units(level, picked)), ids = idsOf(list), known = level.known(), before = level.filled, sheet = level.sheet(), by = [snap(dx), snap(dy)];
    if (!by[0] && !by[1]) return {};
    let said = null;
    level.shift(ids, ...by);
    if (list.length === 1) {
      const [unit] = list, one = unit.group ? sheet.borders.get(unit.group) : sheet.boxes.get(unit.part);
      const home = level.home(sheet, Place.shift(one, ...by).middle, unit.group ? level.family(unit.group) : []);
      if (home !== unit.up) {
        put(level, unit, home);
        said = { key: home ? "edit_into" : "edit_alone", x: nameOf(level, unit), y: home && nameOf(level, { group: home }) };
        level.sweep(before);
      }
    }
    return { said: level.settle(ids, known) && !said ? { key: "edit_moved_little" } : said };
  }

  const ALONG = { left: true, middle: true, right: true, top: false, centre: false, bottom: false };
  /** Put things in one line. What would lie on each other then stands one after the other. */
  function align(level, picked, { how }) {
    const list = placed(level, picked, 2), flat = ALONG[how], [low, high, size] = flat ? ["x", "right", "w"] : ["y", "bottom", "h"], [near, far, long] = flat ? ["y", "bottom", "h"] : ["x", "right", "w"];
    const from = Math.min(...list.map(({ box }) => box[low])), to = Math.max(...list.map(({ box }) => box[high]));
    const at = ({ box }) => snap(how === "left" || how === "top" ? from : how === "right" || how === "bottom" ? to - box[size] : (from + to - box[size]) / 2);
    let next = -Infinity;
    return stand(level, list.sort((a, b) => a.box[near] - b.box[near]).map((unit) => {
      const start = Math.max(next, unit.box[near]);
      next = start + unit.box[far] - unit.box[near] + BESIDE;
      return { ...unit, to: flat ? [at(unit), start] : [start, at(unit)], long };
    }));
  }
  /** The same space between things. */
  function spread(level, picked, { how }) {
    const list = placed(level, picked, 3), flat = how === "across", [near, far, long] = flat ? ["x", "right", "w"] : ["y", "bottom", "h"];
    list.sort((a, b) => a.box[near] - b.box[near]);
    const from = list[0].box[near], room = list.at(-1).box[far] - from - list.reduce((sum, { box }) => sum + box[long], 0), gap = Math.max(BESIDE, room / (list.length - 1));
    let next = from;
    return stand(level, list.map((unit) => { const at = snap(next); next += unit.box[long] + gap; return { ...unit, to: flat ? [at, unit.box.y] : [unit.box.x, at] }; }));
  }
  function placed(level, picked, least) {
    // The things in one group, when only that group is picked.
    const [home] = picked.groups, alone = picked.groups.length === 1 && !picked.parts.length;
    const inside = () => [...Object.keys(level.groups).filter((id) => level.upOf(id) === home).map((id) => ({ group: id, ids: level.members(id) })),
      ...Object.keys(level.parts).filter((id) => level.part(id).in === home).map((id) => ({ part: id, ids: [id] }))].filter((unit) => unit.ids.length);
    const list = alone ? inside() : units(level, picked);
    if (list.length < least) throw new No("edit_pick_more", { n: least });
    const { boxes, borders } = level.sheet();
    return list.map((unit) => ({ ...unit, box: unit.group ? borders.get(unit.group) : boxes.get(unit.part) }));
  }
  function stand(level, list) {
    const known = level.known(), moves = list.map(({ ids, box, to }) => [ids, to[0] - box.x, to[1] - box.y]);
    if (moves.every(([, dx, dy]) => !dx && !dy)) return { said: { key: "edit_there_already" } };
    for (const [ids, dx, dy] of moves) if (dx || dy) level.shift(ids, dx, dy);
    return { said: level.settle(idsOf(list), known) ? { key: "edit_moved_little" } : null };
  }

  /** What stands almost in line comes exactly in line. Without a choice, it is for the whole drawing. */
  function tidy(level, picked) {
    const tree = picked.parts.length || picked.groups.length ? null : Sheet.fresh(Sheet.open(level.source));
    if (tree) {
      const same = Array.isArray(grown(level));
      for (const [id, one] of tree) level.places[id] = [one.x, one.y];
      return { said: { key: same ? "edit_there_already" : "edit_tidy" } };
    }
    const chosen = idsOf(units(level, picked)), ids = chosen.length > 1 ? chosen : Object.keys(level.parts), known = level.known(), { drawing, boxes } = level.sheet();
    for (const [axis, size] of [["x", "w"], ["y", "h"]]) {
      const middle = (id) => boxes.get(id)[axis] + boxes.get(id)[size] / 2, rows = [];
      for (const id of [...ids].sort((a, b) => middle(a) - middle(b))) {
        const row = rows.at(-1);
        if (row && middle(id) - middle(row[0]) < 60) row.push(id); else rows.push([id]);
      }
      for (const row of rows) {
        const line = snap(row.reduce((sum, id) => sum + middle(id), 0) / row.length), next = new Map(boxes);
        for (const id of row) { const one = boxes.get(id), by = line - middle(id); next.set(id, Place.shift(one, ...(axis === "x" ? [by, 0] : [0, by]))); }
        if (row.length > 1 && [...Sheet.clashes(drawing, next)].every((clash) => known.has(clash))) for (const id of row) boxes.set(id, next.get(id));
      }
    }
    let moved = 0;
    for (const id of ids) {
      const { x, y } = boxes.get(id), [wasX, wasY] = level.places[id];
      if (x !== snap(wasX) || y !== snap(wasY)) { level.places[id] = [x, y, YOU]; moved += 1; }
    }
    return { said: { key: moved ? "edit_tidy" : "edit_there_already" } };
  }

  /* ---------- copies ---------- */

  /** Parts with all that belongs to them: arrows between them, whole groups, and the drawings inside. */
  function clip(data, path, picked) {
    const level = new Level(copy(data), path), list = units(level, { parts: [], groups: [], ...picked }), ids = idsOf(list), groups = picks(list).groups, inner = {};
    if (!ids.length) return null;
    const dig = (id) => { if (!id || inner[id]) return; inner[id] = level.data.inner[id]; Object.values(Change.holds(inner[id])).forEach(dig); };
    ids.forEach((id) => dig(level.part(id).inside));
    const only = (table, keys) => Object.fromEntries(keys.map((key) => [key, level[table][key]]));
    return {
      parts: only("parts", ids), groups: only("groups", groups.flatMap((id) => level.family(id))), places: only("places", ids), inner, picked: picks(list),
      links: only("links", Object.keys(level.links).filter((key) => ends(key).every((id) => ids.includes(id)))),
    };
  }
  /** Copies get ids of their own, also inside. So a change in a copy never changes the first one. */
  function paste(level, _, { clip: from, dx = 0, dy = 0 }) {
    if (!from) throw new No("edit_nothing_copied");
    level.begin();
    const known = level.known(), ids = new Map(), groups = new Map(), twins = new Map(), up = (id) => groups.get(id) || (id in level.groups ? id : undefined);
    let lost = false;
    for (const id of Object.keys(from.groups)) { groups.set(id, freeId(level.groups, id)); level.groups[groups.get(id)] = {}; }
    for (const [id, value] of Object.entries(from.groups)) { const one = full(value); level.put("groups", groups.get(id), { ...one, in: up(one.in) }); }
    for (const [id, value] of Object.entries(from.parts)) {
      const now = freeId(level.parts, id), one = full(value), [x, y] = from.places[id];
      if (one.inside && level.path.length + deep(from.inner, one.inside) > DEEPEST) { delete one.inside; lost = true; }
      ids.set(id, now);
      level.put("parts", now, { ...one, in: up(one.in), inside: one.inside && twin(level.data, from.inner, one.inside, twins) });
      level.places[now] = [snap(x), snap(y), YOU];
    }
    for (const [key, value] of Object.entries(from.links)) {
      const [start, end] = ends(key).map((id) => ids.get(id)), { leaves, enters, ...one } = full(value), holds = (id) => "inside" in level.part(id);
      level.put("links", freeLink(level.links, start, end), { ...one, name: one.name || "", leaves: holds(start) ? leaves : undefined, enters: holds(end) ? enters : undefined });
    }
    level.settle([...ids.values()], known, [snap(dx), snap(dy)]);
    return { picked: { parts: from.picked.parts.map((id) => ids.get(id)), groups: from.picked.groups.map((id) => groups.get(id)) }, said: lost ? { key: "edit_copy_shallow" } : null };
  }
  const duplicate = (level, picked) => { const from = clip(level.data, level.path, picked); if (!from) throw new No("edit_pick_first"); return paste(level, picked, { clip: from }); };
  function twin(data, from, id, twins) {
    if (twins.has(id)) return twins.get(id);
    const key = freeId(data.inner ||= {}, id), one = data.inner[key] = copy(from[id]);
    twins.set(id, key);
    for (const [part, held] of Object.entries(Change.holds(one))) one.parts[part].inside = twin(data, from, held, twins);
    return key;
  }
  const deep = (inner, id) => 1 + Math.max(0, ...Object.values(Change.holds(inner[id])).map((held) => deep(inner, held)));

  /* ---------- drawings inside ---------- */

  /** Several parts become one part that holds them. An arrow from outside then arrives at the same
   *  part, one level down. The steps between them become a run inside, and one step stands for it. */
  function nest(level, picked, { name = "" }) {
    const list = some(units(level, picked)), ids = idsOf(list), mine = new Set(ids), known = level.known(), before = level.filled, { boxes } = level.sheet();
    if (level.path.length + 1 + Math.max(0, ...ids.map((id) => level.part(id).inside).filter(Boolean).map((id) => deep(level.data.inner, id))) > DEEPEST) throw new No("edit_deepest");
    const id = freeId(level.parts, idFrom(name, "part")), key = freeId(level.data.inner ||= {}, id), up = common(level, list), middle = Place.around(ids.map((one) => boxes.get(one))).middle;
    const groups = picks(list).groups.flatMap((one) => level.family(one)), inner = level.data.inner[key] = { groups: {}, parts: {}, links: {}, runs: {}, places: {}, sizes: Place.SIZES }, moved = new Map();
    for (const one of groups) { const { in: over, ...entry } = full(level.groups[one]); inner.groups[one] = groups.includes(over) ? { ...entry, in: over } : over ? entry : level.groups[one]; }
    for (const one of ids) { const { in: over, ...entry } = level.part(one); inner.parts[one] = groups.includes(over) ? { ...entry, in: over } : entry; inner.places[one] = level.places[one]; }
    for (const one of Object.keys(level.links)) {
      const [start, end] = ends(one), leaves = mine.has(start), enters = mine.has(end);
      if (!leaves && !enters) continue;
      if (leaves && enters) inner.links[one] = level.links[one];
      else {
        const now = freeLink(level.links, leaves ? id : start, enters ? id : end), entry = full(level.links[one]);
        level.links[now] = leaves ? { ...entry, leaves: start } : { ...entry, enters: end };
        moved.set(one, now);
      }
      delete level.links[one];
    }
    const lost = nestRuns(level, id, mine, moved, inner);
    for (const one of groups) delete level.groups[one];
    for (const one of ids) { delete level.parts[one]; delete level.places[one]; }
    level.put("parts", id, { name: name || id, in: up, inside: key });
    const [w, h] = Sheet.size(Sheet.open(level.source), id);
    level.places[id] = [snap(middle[0] - w / 2), snap(middle[1] - h / 2), YOU];
    level.sweep(before);
    level.settle([id], known);
    return { picked: { parts: [id] }, said: { key: "edit_nested", n: ids.length, lost } };
  }
  /** Steps that only touch the parts inside go inside. Steps that stand together become one run, so the
   *  order stays the same. Returns how many answers to "what if this stops?" had no place any more. */
  function nestRuns(level, id, mine, moved, inner) {
    const within = ({ on }) => { const [, start, , end] = Change.STEP.exec(on) || []; return start ? mine.has(start) && mine.has(end) : mine.has(on); };
    let lost = 0;
    const small = (step) => {
      const without = Object.entries(step.without || {}), stay = without.filter(([part]) => mine.has(part));
      lost += without.length - stay.length;
      if (step.without) step.without = Object.fromEntries(stay);
      return step;
    };
    const big = (step) => {
      for (const part of Object.keys(step.without || {})) if (mine.has(part)) { step.without[id] ??= step.without[part]; delete step.without[part]; }
      return step;
    };
    const walk = (list, name) => {
      const out = [];
      let block = [];
      const close = () => {
        if (!block.length) return;
        const run = freeId(inner.runs, "run"), steps = plain(block);
        inner.runs[run] = { name, steps: block };
        out.push({ on: id, say: steps[0].say, run });
        steps.forEach(small);
        block = [];
      };
      for (const raw of list) {
        const kind = kindOf(raw);
        if (plain([raw]).every(within)) { block.push(raw); continue; }
        close();
        out.push(kind ? { ...raw, [kind]: waysOf(raw).map((way) => walk(way, name)) } : big(raw));
      }
      close();
      return out;
    };
    for (const [key, run] of Object.entries(level.source.runs || {})) run.steps = walk(run.steps || [], run.name || key);
    rekey(level, moved);
    return lost;
  }

  /** Take the drawing out of a part. The doors in it and the runs in it aren't there any more. */
  function empty(one, id) {
    const { inside, ...rest } = one.parts[id];
    one.parts[id] = rest;
    for (const [key, value] of Object.entries(one.links || {})) {
      if (typeof value === "string") continue;
      const [start, end] = ends(key);
      if (start === id) delete value.leaves;
      if (end === id) delete value.enters;
    }
    for (const run of Object.values(one.runs || {})) for (const step of plain(run.steps)) if (step.on === id) delete step.run;
  }
  function hollow(level, { parts: [id] }) {
    if (!level.parts[id]?.inside) throw new No("edit_not_there");
    empty(level.source, id);
    return { said: { key: "edit_hollow", x: level.part(id).name } };
  }
  /** Two boxes can hold the same drawing. This one gets a copy, so that a change here changes only it. */
  function own(level, { parts: [id] }) {
    const inside = level.parts[id]?.inside;
    if (!inside) throw new No("edit_not_there");
    level.parts[id].inside = twin(level.data, level.data.inner, inside, new Map());
    return { said: { key: "edit_own", x: level.part(id).name } };
  }

  /* ---------- what is known ---------- */

  /** The value of a fact. Who types it is its source. Nothing means "not known", and null takes it away. */
  function fact(level, picked, { name, value }) {
    return facts(level, picked, name, (now) => { if (value === null) delete now[name]; else now[name] = value === "" ? [] : [value, SAID]; });
  }
  function source(level, picked, { name, source: from }) {
    return facts(level, picked, name, (now) => {
      const [value] = [now[name]].flat();
      if (value === undefined) throw new No("edit_not_there");
      now[name] = from ? [value, from] : [value];
    });
  }
  function facts(level, { parts: [part], links: [key] }, name, change) {
    const table = part ? "parts" : "links", id = part || key;
    if (!name || !(id in level[table])) throw new No("edit_pick_first");
    const known = level.known(), now = { ...full(level[table][id]).facts };
    change(now);
    level.change(table, id, { facts: Object.keys(now).length ? now : undefined });
    if (part && level.source.show === name) level.settle([part], known);
    return {};
  }

  /** The name of the open drawing: the title, or the name of the box that holds it. */
  function title(level, _, { name }) {
    if (!name) throw new No("edit_needs_name");
    if (!level.holder) { level.data.title = name; return {}; }
    return set(new Level(level.data, level.path.slice(0, -1)), { parts: [level.holder.id], groups: [], links: [] }, { name });
  }
  /** New values for the look, or for another one of the drawing (`theme`). */
  function look({ data }, _, { theme, ...fields }) {
    const other = theme && data.looks?.[theme], next = { ...(other || data.look), ...copy(fields) };
    for (const [key, value] of Object.entries(next)) if (value === null) delete next[key];
    if (other) data.looks[theme] = next; else data.look = next;
    return {};
  }
  /** Another look becomes the one of the drawing, and the old one waits in its place. Icons and what moves stay. */
  const STAY = ["icons", "packs", "fonts", "rider", "riders"];
  function choose({ data }, _, { theme }) {
    const other = data.looks?.[theme], split = (one) => [0, 1].map((n) => Object.fromEntries(Object.entries(one || {}).filter(([key]) => STAY.includes(key) === Boolean(n))));
    if (!other) throw new No("edit_not_there");
    const [old, kept] = split(data.look), [next, own] = split(other);
    data.look = { ...next, ...own, ...kept }; data.looks[theme] = old;
    return {};
  }
  /** What runs on the arrows. Every look of the drawing takes it. */
  function rider({ data }, _, { rider: one, riders }) {
    data.look = { ...data.look, rider: copy(one), riders: copy(riders) };
    for (const other of Object.values(data.looks || {})) other.rider = copy(one);
    return {};
  }
  /** One box in a colour of its own. `fills` are for a look that has no such colours: then only boxes that ask have one. */
  function dye(level, { parts: [id] }, { colour, fills }) {
    if (!(id in level.parts)) throw new No("edit_pick_first");
    if (fills) level.data.look = { ...level.data.look, fills: copy(fills), colour: "own" };
    level.change("parts", id, { colour });
    return {};
  }
  /** One box wears an icon. `icon` is a new one, and it gets a name of its own. */
  const OWN = "own-";
  function wear(level, { parts: [id] }, { icon, name, icons }) {
    if (!(id in level.parts)) throw new No("edit_pick_first");
    let called = name;
    if (icon) {
      const all = { ...level.data.look?.icons };
      called = Object.keys(all).find((one) => one.startsWith(OWN) && Change.same(all[one], icon));
      if (!called) { let n = 1; while (`${OWN}${n}` in all) n += 1; called = `${OWN}${n}`; }
      level.data.look = { ...level.data.look, icons: { ...all, [called]: copy(icon) } };
    }
    const more = icons && icons.filter((one) => one !== called);
    level.change("parts", id, { icon: called, ...(more ? { icons: more.length ? more : undefined } : {}) });
    return {};
  }
  /** All line icons come from another pack that the drawing has. An icon that isn't there goes back to the sign of
   *  its role, and the answer says how many those are. */
  function pack({ data }, _, { pack: to }) {
    const icons = data.look?.icons || {}, lost = new Set(), packs = data.look?.packs || {};
    if (!(to in packs)) throw new No("edit_not_there");
    for (const one of [data, ...Object.values(data.inner || {})]) for (const [id, value] of Object.entries(one.parts || {})) {
      const [from, name] = String(full(value).icon || "").split("/");
      if (!name || from === to || !(from in packs)) continue;
      const now = { ...value };
      if (`${to}/${name}` in icons) now.icon = `${to}/${name}`; else { delete now.icon; lost.add(name); }
      one.parts[id] = now;
    }
    return { said: lost.size ? { key: "edit_pack_lost", n: lost.size, x: [...lost].slice(0, 4).join(", ") } : null };
  }

  /* ---------- runs ---------- */

  /** Every step of a level, and the list that it stands in. A place is { run, at }, counted in the order
   *  of the rows. */
  function stepsOf(level, only) {
    return Object.entries(level.source.runs || {}).filter(([id]) => only === undefined || id === only).flatMap(([run, { steps }]) => {
      const lists = [steps, ...steps.filter(kindOf).flatMap((raw) => (raw[kindOf(raw)] = waysOf(raw)))];
      return Runs.flat(steps).map(({ raw }, at) => ({ run, at, step: raw, list: lists.find((list) => list.includes(raw)) }));
    });
  }
  function stepAt(level, { run, at }) {
    const found = stepsOf(level, run)[at];
    if (!found) throw new No("edit_not_there");
    return found;
  }
  /** A run without steps goes away, and a split with one way left is a plain list again. */
  function tidyRuns(level) {
    for (const [id, one] of Object.entries(level.source.runs || {})) {
      one.steps = one.steps.flatMap((raw) => {
        const kind = kindOf(raw), ways = kind ? waysOf(raw).filter((way) => way.length) : [];
        return !kind ? [raw] : ways.length > 1 ? [{ ...raw, [kind]: ways }] : ways[0] || [];
      });
      if (!one.steps.length) delete level.source.runs[id];
    }
  }
  /** The same steps on arrows with other keys. */
  function rekey(level, keys) {
    for (const { step } of stepsOf(level)) {
      const [, start, way, end, more] = Change.STEP.exec(step.on) || [], now = start && keys.get(`${start} > ${end}${more ? ` #${more}` : ""}`);
      if (now) step.on = way === ">" ? now : now.replace(" > ", " < ");
    }
  }

  /** A new step after another one (`after`), or at the end. Without a run, a new one begins. */
  function step(level, _, { run: id, after, on, say: words, name = "", ...fields }) {
    const found = Change.STEP.exec(on), key = found && `${found[1]} > ${found[3]}${found[4] ? ` #${found[4]}` : ""}`;
    if (found ? !(key in level.links) : !(on in level.parts)) throw new No("edit_not_there");
    const run = id || freeId(level.runs, idFrom(name, "run")), parts = found ? [found[1], found[3]] : [on];
    const entry = found && full(level.links[key]), one = { on, say: words || (entry?.name) || parts.map((part) => level.part(part).name || part).join(" > "), ...fields };
    if (!level.runs[run]) level.runs[run] = { name: name || run, steps: [] };
    if (after === undefined) level.runs[run].steps.push(one);
    else { const { list, step: before } = stepAt(level, { run, at: after }); list.splice(list.indexOf(before) + 1, 0, one); }
    return { picked: { steps: [{ run, at: stepsOf(level, run).findIndex((row) => row.step === one) }] } };
  }
  /** New values for one step: what happens (`say`), how long it takes, and what happens without a part. */
  function stepSet(level, { steps: [at] }, { say: words, takes, without }) {
    if (!at) throw new No("edit_pick_first");
    const { step: one } = stepAt(level, at);
    if (words !== undefined) { if (!words) throw new No("edit_needs_name"); one.say = words; }
    if (takes !== undefined) {
      if (takes && Runs.timeOf(takes) === null) throw new No("edit_no_time", { x: takes });
      if (takes) one.takes = takes; else delete one.takes;
    }
    if (without) {
      one.without = { ...one.without, ...without };
      for (const [part, answer] of Object.entries(one.without)) {
        if (!answer) delete one.without[part];
        else if (!(part in level.parts) || !/^(stop|go on)(:|$)/.test(answer)) throw new No("edit_not_there");
      }
      if (!Object.keys(one.without).length) delete one.without;
    }
    return {};
  }
  /** One step earlier or later in its own list. */
  function stepMove(level, { steps: [at] }, { by }) {
    if (!at) throw new No("edit_pick_first");
    const { run, step: one, list } = stepAt(level, at), from = list.indexOf(one), other = list[from + by];
    if (!other || kindOf(other)) throw new No("edit_no_further");
    list.splice(from, 1); list.splice(from + by, 0, one);
    return { picked: { steps: [{ run, at: stepsOf(level, run).findIndex((row) => row.step === one) }] } };
  }

  /** Another name for a run. */
  function rerun(level, _, { run, name }) {
    if (!(run in level.runs)) throw new No("edit_not_there");
    if (!name) throw new No("edit_needs_name");
    level.runs[run].name = name;
    return {};
  }

  const ACTS = {
    add, set, rename: (level, picked, { name }) => set(level, picked, { name }), remove, link, turn, group, ungroup, into, out, move, align, spread, tidy, paste, duplicate, nest, hollow, own,
    fact, source, title, look, choose, rider, dye, wear, pack, run: rerun, step, "step set": stepSet, "step move": stepMove,
  };
  return { run, clip, home, NAMES: Object.keys(ACTS) };
})();
if (typeof module === "object") module.exports = Acts;
