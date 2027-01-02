/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Mouse, finger and pen on the paper of the editor. A finger moves the paper, and pulls only what is picked.
 * When it stays, it lifts a box or opens the menu. Everything that a hand does here has a button, too. */
const Hands = (() => {
  "use strict";
  const { UNIT, snap } = Place, HOLD = 450, TWICE = 350, FINGER = 9, MOUSE = 4, NEAR = 14, NEW = [168, 72];

  function start(ed) {
    const { canvas, app, make } = ed, { say } = app, fingers = new Map();
    let drag = null, pinch = null, holding = 0, pen = null, last = { time: 0 }, mouse = null, touched = false;
    const twin = (value, by) => snap(value + by) - snap(value);

    /* ---------- the field on the paper ---------- */
    const field = make("textarea", { id: "edit-pen", rows: 1, spellcheck: false, autocomplete: "off", hidden: true });
    ed.box.append(field);
    let writing = null;
    /** Write on the paper, in the box `one`. `save` gets the words, and nothing at all when people press Escape. */
    ed.write = (one, value, hint, save) => {
      stop(true);
      const from = ed.screen(one.x, one.y), k = ed.view.k;
      writing = { save, one };
      Object.assign(field, { value, placeholder: hint, hidden: false });
      field.setAttribute("aria-label", hint);
      Object.assign(field.style, { left: `${from.x}px`, top: `${from.y}px`, width: `${Math.max(120, one.w * k)}px`, minHeight: `${Math.max(ed.mode.big ? 44 : 32, one.h * k)}px` });
      field.focus(); field.select(); lift();
    };
    function stop(keep) {
      if (!writing) return;
      const { save } = writing, words = field.value.trim().replace(/\s+/g, " ");
      writing = null; field.hidden = true; ed.over = ""; document.body.style.transform = "";
      save(keep ? words : null);
      canvas.focus({ preventScroll: true });
    }
    ed.stopWriting = stop;
    Object.defineProperty(ed, "writing", { get: () => Boolean(writing) });
    field.addEventListener("keydown", (event) => { if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); stop(true); } else if (event.key === "Escape") stop(false); event.stopPropagation(); });
    field.addEventListener("blur", () => stop(true));
    /** The keyboard of a phone can lie over the field. Then the page goes up as far as it must. */
    const eye = self.visualViewport;
    function lift() { if (!eye || !writing) return; const under = field.getBoundingClientRect().bottom + 16 - eye.offsetTop - eye.height; document.body.style.transform = under > 0 ? `translateY(${-under}px)` : ""; }
    eye?.addEventListener("resize", lift);

    /* ---------- things that need a place ---------- */
    const dashed = ({ x, y, w, h }, round = 9) => `<rect class="new" x="${x}" y="${y}" width="${w}" height="${h}" rx="${round}"/>`;
    /** A new box where the press was. It gets its name first, because its name also names it in the data. */
    ed.add = (x, y, from) => {
      const one = Place.box(snap(x - NEW[0] / 2), snap(y - NEW[1] / 2), ...NEW);
      ed.pick(); ed.tool = "select"; ed.from = null; ed.tell(null); ed.over = dashed(one); ed.draw();
      ed.write(one, "", say("edit_name_it"), (name) => { if (name === null) return ed.draw(); ed.do("add", { name: name || say("edit_new_part"), at: [x, y], from }); ed.reveal(); return ed.draw(); });
    };
    /** Beside a box, with an arrow to it. */
    ed.beside = (side) => {
      const [id] = ed.sel.parts, one = ed.seen.sheet.boxes.get(id), [dx, dy] = ed.SIDES[side], far = [one.w / 2 + NEW[0] / 2 + 96, one.h / 2 + NEW[1] / 2 + 72];
      ed.add(one.x + one.w / 2 + dx * far[0], one.y + one.h / 2 + dy * far[1], id);
    };
    ed.connect = (from, to) => { ed.tool = "select"; ed.from = null; if (ed.do("link", { from, to })) ed.rename(); };
    /** A name for what is picked: a box on the paper, and a phone uses the card. */
    ed.rename = () => {
      const { kind } = ed;
      if (ed.mode.thin || kind === "door" || !ed.seen) return ed.focus?.("name");
      const { boxes, borders, labels, lines } = ed.seen.sheet, { parts: [id], groups: [group], links: [key] } = ed.sel;
      const middle = (line) => { const [[ax, ay], [bx, by]] = line.slice(Math.floor((line.length - 1) / 2)); return Place.box((ax + bx) / 2 - 70, (ay + by) / 2 - 16, 140, 32); };
      const [one, value, hint] = kind === "part" ? [boxes.get(id), ed.part(id).name || id, "edit_name_it"] : kind === "group" ? [{ ...borders.get(group), w: Math.min(borders.get(group).w, 260), h: 30 }, ed.group(group).name || group, "edit_name_it"]
        : kind === "link" ? [labels.get(key) || middle(lines.get(key)), ed.link(key).name || "", "edit_goes"] : [];
      if (!one) return undefined;
      ed.busy = true; ed.mark(); ed.draw();
      return ed.write(one, value, say(hint), (name) => { ed.busy = false; if (name === null || name === value || (!name && kind !== "link")) return ed.draw(); return kind === "link" ? ed.do("set", { name }, { keep: true }) : ed.do("rename", { name }, { keep: true }); });
    };
    /** Put a border around what is picked, or make one box of it. The name comes first here, too. */
    ed.around = (name) => {
      if (!ed.parts.length) return;
      const { boxes, borders } = ed.seen.sheet, one = Place.around([...ed.sel.parts.map((id) => boxes.get(id)), ...ed.sel.groups.map((id) => borders.get(id))]), nest = name === "nest";
      const spot = nest ? Place.box(snap(one.x + one.w / 2 - NEW[0] / 2), snap(one.y + one.h / 2 - NEW[1] / 2), ...NEW) : Place.grow(one, 24), { sel } = ed;
      ed.tool = "select"; ed.over = dashed(spot, nest ? 9 : 14); ed.draw();
      ed.write(nest ? spot : { ...spot, w: Math.min(spot.w, 260), h: 30, y: spot.y - 6 }, "", say("edit_name_it"), (words) => {
        if (words === null) return ed.draw();
        ed.sel = sel;
        return ed.do(name, { name: words || say(nest ? "edit_new_part" : "edit_new_group") });
      });
    };

    /* ---------- what is under a hand ---------- */
    const point = ({ clientX, clientY }) => { const frame = canvas.getBoundingClientRect(); return [clientX - frame.left, clientY - frame.top]; };
    /** A finger is not a point. When it lands beside a box, it meant the box. */
    function nearBox(x, y) {
      let best, far = NEAR;
      for (const [id, one] of ed.seen?.sheet.boxes || []) { const a = ed.screen(one.x, one.y), z = ed.screen(one.right, one.bottom), long = Math.hypot(Math.max(a.x - x, 0, x - z.x), Math.max(a.y - y, 0, y - z.y)); if (long < far) { far = long; best = id; } }
      return best;
    }
    const over = (x, y, skip) => [...ed.seen?.sheet.boxes || []].find(([id, one]) => id !== skip && x > one.x && x < one.right && y > one.y && y < one.bottom)?.[0];
    const inside = (a, b) => { const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y), r = Math.max(a.x, b.x), q = Math.max(a.y, b.y); return [...ed.seen?.sheet.boxes || []].filter(([, one]) => one.middle[0] > x && one.middle[0] < r && one.middle[1] > y && one.middle[1] < q).map(([id]) => id); };
    const find = (event, touch) => {
      const near = (name) => event.target.closest(`[data-${name}]`)?.dataset[name], link = near("link"), id = near("part") || (touch && !link ? nearBox(...point(event)) : undefined);
      return { handle: near("handle"), into: near("into"), id, link: id ? undefined : link, door: near("door"), group: near("group") };
    };

    /* ---------- pulling ---------- */
    /** What moves with this hand: everything that is picked, or only the thing under it. */
    function lifts({ id, group }) {
      const { sel } = ed, mine = id ? ed.parts.includes(id) : sel.groups.includes(group);
      return mine ? sel : id ? { ...sel, parts: [id], groups: [], links: [], door: null } : { ...sel, parts: [], groups: [group], links: [], door: null };
    }
    function begin(event) {
      const [x, y] = point(event);
      if (drag.t === "move") {
        ed.sel = drag.sel; ed.adding = false; ed.menu = null; ed.tell(null);
        drag.ids = ed.parts; drag.copy = event.altKey; ed.busy = true;
        ed.draw();
      } else if (drag.t === "around" || drag.t === "group") drag.from = ed.paper(drag.x, drag.y);
      drag.moved = true; canvas.classList.toggle("held", drag.t === "paper" || drag.t === "move");
      pull(x, y);
    }
    function pull(x, y) {
      const at = ed.paper(x, y), { k } = ed.view;
      if (drag.t === "paper") ed.panned = true;
      if (drag.t === "paper") return ed.pan(drag.view.x + x - drag.x, drag.view.y + y - drag.y);
      if (drag.t === "around" || drag.t === "group") { const a = drag.from; drag.to = at; ed.over = dashed({ x: Math.min(a.x, at.x), y: Math.min(a.y, at.y), w: Math.abs(at.x - a.x), h: Math.abs(at.y - a.y) }, 12); return ed.mark(); }
      if (drag.t === "arrow") {
        drag.to = over(at.x, at.y, drag.id); drag.at = at;
        ed.over = `<path class="way" d="M${drag.start.join(" ")}L${at.x} ${at.y}"/>${drag.to ? ring(ed.seen.sheet.boxes.get(drag.to)) : dashed(Place.box(at.x - NEW[0] / 2, at.y - NEW[1] / 2, ...NEW))}`;
        return ed.mark();
      }
      const one = lead(), dx = twin(one.x, (x - drag.x) / k), dy = twin(one.y, (y - drag.y) / k);
      if (dx === drag.dx && dy === drag.dy) return undefined;
      drag.dx = dx; drag.dy = dy;
      // A copy only shows where it will stand, and the first ones stay.
      const { boxes, borders } = ed.seen.sheet;
      if (drag.copy) { ed.over = drag.ids.map((id) => dashed(Place.shift(boxes.get(id), dx, dy))).join(""); return ed.mark(); }
      const now = ed.slide(drag.ids, dx, dy), { parts, groups } = ed.sel, moved = Place.shift(one, dx, dy);
      let target = null;
      if (parts.length + groups.length === 1) { const home = Acts.home(borders, moved.middle, groups.length ? ed.family(groups[0]) : []); if (home !== (groups.length ? ed.upOf(groups[0]) : ed.part(parts[0]).in)) target = home; }
      ed.over = `${target ? ring(now.borders.get(target), 0) : ""}${inLine(now.boxes, moved)}`;
      return ed.mark(now);
    }
    const lead = () => { const { boxes, borders } = ed.seen.sheet, { parts, groups } = ed.sel; return groups.length === 1 && !parts.length ? borders.get(groups[0]) : parts.length === 1 && !groups.length ? boxes.get(parts[0]) : Place.around(drag.ids.map((id) => boxes.get(id))); };
    const ring = (one, by = 5) => `<rect class="ring strong" x="${one.x - by}" y="${one.y - by}" width="${one.w + 2 * by}" height="${one.h + 2 * by}" rx="14"/>`;
    /** A line where it stands exactly in line with another box. */
    function inLine(boxes, moved) {
      const [mx, my] = moved.middle, near = { x: null, y: null };
      for (const [id, one] of boxes) {
        if (drag.ids.includes(id)) continue;
        const [x, y] = one.middle;
        if (x === mx && (!near.x || Math.abs(y - my) < Math.abs(near.x.middle[1] - my))) near.x = one;
        if (y === my && (!near.y || Math.abs(x - mx) < Math.abs(near.y.middle[0] - mx))) near.y = one;
      }
      return `${near.x ? `<path class="even" d="M${mx} ${Math.min(moved.y, near.x.y) - 14}V${Math.max(moved.bottom, near.x.bottom) + 14}"/>` : ""}${near.y ? `<path class="even" d="M${Math.min(moved.x, near.y.x) - 14} ${my}H${Math.max(moved.right, near.y.right) + 14}"/>` : ""}`;
    }
    /** Take a pull back, as if nothing had happened. */
    ed.drop = (quiet = false) => {
      const was = drag;
      clearTimeout(holding); drag = null; ed.busy = false; ed.over = ""; canvas.classList.remove("held");
      if (was?.moved && was.t === "move") { ed.settle(); if (!quiet) ed.draw(); } else ed.mark();
      return Boolean(was?.moved);
    };
    function end(event) {
      const was = drag, [x, y] = point(event), at = ed.paper(x, y);
      ed.drop(true);
      if (was.t === "paper") return undefined;
      if (was.t === "around" || was.t === "group") {
        const ids = was.to ? inside(was.from, was.to) : [];
        if (was.t === "group" && !ids.length) { ed.tell(say("edit_none_in_there")); ed.tool = "select"; return ed.draw(); }
        ed.pickParts(was.more ? [...ed.parts, ...ids] : ids); ed.tell(null);
        if (was.t === "group") return ed.around("group");
        return ed.draw();
      }
      if (was.t === "arrow") return was.to ? ed.connect(was.id, was.to) : ed.add(at.x, at.y, was.id);
      if (!was.dx && !was.dy) return ed.draw();
      if (was.copy) return ed.do("paste", { clip: Acts.clip(ed.data, ed.path, ed.sel), dx: was.dx, dy: was.dy });
      return ed.do("move", { dx: was.dx, dy: was.dy });
    }

    /** A finger that stays: a box or a group comes along, and the paper opens its menu. */
    function held() {
      if (!drag || drag.moved || ed.tool !== "select") return;
      navigator.vibrate?.(8);
      const { id, group, link, door, x, y } = drag;
      if ((id || group) && !link && !door) { ed.sel = lifts(drag); drag = { ...drag, t: "move", sel: ed.sel, lifted: true }; ed.tell(null); return void ed.draw(); }
      if (link || door) { drag = null; return void ed.openMenu({ link, door }, x, y); }
      drag = { ...drag, t: "around", menu: true };
      const a = ed.paper(x, y), r = NEAR / ed.view.k;
      ed.over = dashed({ x: a.x - r, y: a.y - r, w: 2 * r, h: 2 * r }, 12 / ed.view.k); ed.mark();
    }

    canvas.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "pen") pen = event.pointerId; else if (pen !== null && event.pointerType === "touch") return;  // the hand beside a pen
      const touch = touched = event.pointerType === "touch", [x, y] = point(event), field = document.activeElement;
      // What people write in the card belongs to the box that they wrote it for, before the next one is picked.
      if (field?.dataset?.f && ed.box.contains(field)) { if (field.dataset.was !== undefined && field.value !== field.dataset.was) ed.fields[field.dataset.f]?.(field.value.trim(), field); field.blur(); }
      if (ed.finger !== (event.pointerType !== "mouse" && (touch || ed.finger))) { ed.finger = touch; ed.draw(); }
      stop(true); clearTimeout(holding); ed.still();
      if (ed.menu) { ed.menu = null; ed.draw(); return; }
      if (event.button === 2) return;
      fingers.set(event.pointerId, [x, y]);
      if (fingers.size > 1) {
        ed.drop();
        pinch = { from: [...fingers.values()].slice(0, 2), time: pinch?.time ?? event.timeStamp, n: fingers.size, moved: pinch?.moved, ...grip() };
        return;
      }
      canvas.setPointerCapture?.(event.pointerId);
      const found = find(event, touch), base = { ...found, x, y, view: { ...ed.view }, slop: touch ? FINGER : MOUSE, more: event.shiftKey, touch };
      if (ed.hand || event.button === 1) { event.preventDefault(); drag = { ...base, t: "paper", hand: true }; return; }
      if (found.handle) { const one = ed.seen.sheet.boxes.get(ed.sel.parts[0]), [dx, dy] = ed.SIDES[found.handle]; drag = { ...base, t: "arrow", id: ed.sel.parts[0], start: [one.middle[0] + (dx * one.w) / 2, one.middle[1] + (dy * one.h) / 2] }; return; }
      if (ed.tool === "group") { drag = { ...base, t: "group" }; return; }
      const thing = found.id || (!found.link && !found.door && found.group), mine = found.id ? ed.parts.includes(found.id) : ed.sel.groups.includes(found.group);
      const pulls = ed.tool === "select" && !ed.goal && !ed.adding && thing && (!touch || mine) && !(event.shiftKey && !found.id);
      drag = pulls ? { ...base, t: "move", sel: lifts(found), dx: 0, dy: 0 } : { ...base, t: ed.tool === "select" && !thing && !found.link && !found.door && !touch ? "around" : "paper" };
      if (touch && ed.tool === "select") holding = setTimeout(held, HOLD);
    });
    const grip = () => { const [a, b] = [...fingers.values()]; return { far: Math.hypot(a[0] - b[0], a[1] - b[1]), x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2 }; };
    canvas.addEventListener("pointermove", (event) => {
      if (pen !== null && event.pointerType === "touch") return;
      const [x, y] = point(event);
      if (fingers.has(event.pointerId)) fingers.set(event.pointerId, [x, y]);
      if (pinch && fingers.size > 1) {
        if ([...fingers.values()].slice(0, 2).some((one, n) => Math.hypot(one[0] - pinch.from[n][0], one[1] - pinch.from[n][1]) > FINGER)) pinch.moved = true;
        if (!pinch.moved) return;
        const now = grip();
        ed.pan(ed.view.x + now.x - pinch.x, ed.view.y + now.y - pinch.y); ed.zoom(now.far / pinch.far, now.x, now.y, true);
        Object.assign(pinch, now);
        return;
      }
      mouse = ed.paper(x, y); ed.mouse = mouse;
      if (!drag) return;
      if (drag.moved) return void pull(x, y);
      if (Math.hypot(x - drag.x, y - drag.y) < drag.slop) return;
      clearTimeout(holding); begin(event);
    });
    function up(event) {
      if (event.pointerId === pen) pen = null; else if (pen !== null && event.pointerType === "touch") return undefined;
      clearTimeout(holding); fingers.delete(event.pointerId);
      if (pinch) {
        if (fingers.size) return undefined;
        const was = pinch; pinch = null;
        // A short tap with two fingers is Undo, and with three it's Redo.
        if (!was.moved && event.timeStamp - was.time < TWICE) { if (was.n === 2) ed.undo(); else if (was.n === 3) ed.redo(); } else ed.draw();
        return undefined;
      }
      if (!drag) return undefined;
      if (drag.moved) return end(event);
      const was = drag, [x, y] = point(event);
      ed.drop();
      if (was.lifted) { ed.adding = true; ed.tell(ed.kind === "part" ? say("edit_hint_more") : null); return ed.draw(); }
      if (was.menu) return ed.openMenu({}, x, y);
      if (was.hand) return undefined;
      if (was.handle) return ed.beside(was.handle);
      // The drawing may have moved between two presses, so the first one says what people meant.
      const again = event.timeStamp - last.time < TWICE && Math.hypot(x - last.x, y - last.y) < (was.touch ? 26 : 8), what = again ? last.what : { id: was.id, link: was.link, door: was.door, group: was.group, into: was.into };
      last = { time: again ? 0 : event.timeStamp, x, y, what };
      return choose(what, { again, more: was.more, at: ed.paper(x, y) });
    }
    canvas.addEventListener("pointerup", up);
    canvas.addEventListener("pointercancel", (event) => { if (event.pointerId === pen) pen = null; fingers.delete(event.pointerId); pinch = null; ed.drop(); });
    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      const unit = event.deltaMode === 1 ? 16 : 1, [x, y] = point(event);
      if (event.ctrlKey || event.metaKey) return ed.zoom(Math.exp(-Math.max(-60, Math.min(60, event.deltaY * unit)) * 0.01), x, y, true);
      const [dx, dy] = event.shiftKey && !event.deltaX ? [event.deltaY, 0] : [event.deltaX, event.deltaY];
      return ed.pan(ed.view.x - dx * unit, ed.view.y - dy * unit);
    }, { passive: false });
    canvas.addEventListener("contextmenu", (event) => { event.preventDefault(); if (touched) return; const [x, y] = point(event); ed.openMenu(find(event, false), x, y); });

    /* ---------- a press ---------- */
    /** A press on something: pick it, go into it, or what the tool says. */
    function choose({ id, link, door, group, into }, { again = false, more = false, at = null } = {}) {
      const { tool, goal } = ed;
      ed.menu = null;
      if (tool === "steps") return ed.onStep({ id, link }, again);
      if (tool === "part") return at && ed.add(at.x, at.y);
      if (tool === "arrow") {
        if (!id) return undefined;
        if (ed.from) return ed.connect(ed.from, id);
        ed.from = id; ed.tell(say("edit_hint_to")); return ed.draw();
      }
      ed.tell(null);
      if (goal) {
        ed.goal = false;
        const to = id ? ed.part(id).in : group;
        return to ? ed.do("into", { group: to }) : ed.draw();
      }
      if (into) return ed.go([...ed.path, into]);
      if ((more || ed.adding) && (id || (group && !link))) {
        const ids = id ? [id] : ed.members(group), mine = ed.parts, { adding } = ed;
        ed.pickParts(ids.every((one) => mine.includes(one)) ? mine.filter((one) => !ids.includes(one)) : [...mine, ...ids]);
        ed.adding = adding && Boolean(ed.kind);
        return ed.draw();
      }
      ed.adding = false;
      if (door) {
        // Two presses go out to what stands there. Several arrows can share one tag, and each press takes the next one.
        if (again) return ed.go(ed.path.slice(0, -1), { links: [door] });
        ed.pick({ door }); ed.draw(); return ed.reveal();
      }
      if (again && id) return ed.part(id).inside ? ed.go([...ed.path, id]) : ed.rename();
      if (again && at && !link) return ed.add(at.x, at.y);
      const was = ed.kind;
      if (id) ed.pick({ parts: [id] }); else if (link) ed.pick({ links: [link] }); else if (group) ed.pick({ groups: [group] }); else ed.pick();
      if (was !== ed.kind) ed.sheet = "low";
      ed.draw();
      return ed.kind && ed.reveal();
    }
    ed.choose = choose;
    /** Enter on what has the focus. */
    ed.enter = (event) => {
      const thing = document.activeElement?.closest?.("#canvas [data-handle], #canvas [data-part], #canvas [data-link], #canvas [data-group], #canvas [data-door]");
      if (!thing) return ed.kind === "part" ? choose({ id: ed.sel.parts[0] }, { again: true }) : undefined;
      const { handle, part: id, link, group, door } = thing.dataset;
      if (handle) return ed.beside(handle);
      return choose({ id, link, group, door }, { again: Boolean(id) && ed.sel.parts.length === 1 && ed.sel.parts[0] === id, more: event.shiftKey });
    };
    /** The arrow keys move what is picked. */
    ed.nudge = (x, y, far) => { const by = (far ? 4 : 1) * UNIT; return ed.parts.length ? ed.do("move", { dx: x * by, dy: y * by }, { keep: true }) : ed.pan(ed.view.x - x * 120, ed.view.y - y * 120); };
  }

  return { start };
})();
if (typeof module === "object") module.exports = Hands;
