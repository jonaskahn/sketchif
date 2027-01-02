/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Every action of the editor, once: its key, when it works, and what it does. The bars, the menu, the card and
 * the list of all actions read this table. People can change the keys, and the browser remembers them. */
const Keys = (() => {
  "use strict";
  const SHELF = "sketchif keys";
  /** The first key of each action, and its part in the list. Nothing here needs the page. */
  const TABLE = {
    draw: { "tool-select": "V", "tool-part": "P", "tool-arrow": "A", "tool-group": "G", "tool-steps": "S" },
    change: { delete: "Delete", rename: "F2", twice: "Ctrl+D", copy: "Ctrl+C", cut: "Ctrl+X", paste: "Ctrl+V", all: "Ctrl+A", undo: "Ctrl+Z", redo: "Ctrl+Shift+Z", save: "Ctrl+S" },
    groups: { group: "Ctrl+G", ungroup: "Ctrl+Shift+G", lift: "Shift+G", into: "M", parts: "", in: "Ctrl+ArrowDown", out: "Ctrl+ArrowUp", nest: "Ctrl+Enter", hollow: "Shift+Delete", own: "" },
    line: { left: "Ctrl+Shift+ArrowLeft", middle: "", right: "Ctrl+Shift+ArrowRight", top: "Ctrl+Shift+ArrowUp", centre: "", bottom: "Ctrl+Shift+ArrowDown", across: "Alt+H", down: "Alt+V", tidy: "T" },
    arrows: { turn: "R", waits: "W", record: "N", earlier: "Alt+ArrowLeft", later: "Alt+ArrowRight" },
    look: { details: "D", look: "L", icon: "I", find: "/", credits: "", night: "Alt+Shift+D", fit: "0", near: "Shift+2", "zoom-in": "+", "zoom-out": "-", ask: "?" },
  };
  const FIRST = Object.assign({}, ...Object.values(TABLE));
  /** Second keys for the same actions. They give way when people take one of them. */
  const ALSO = { 1: "tool-select", 2: "tool-part", 3: "tool-arrow", 4: "tool-group", 5: "tool-steps", Backspace: "delete", "Shift+Backspace": "hollow", "=": "zoom-in", "Ctrl+K": "ask", "Ctrl+/": "ask", "Ctrl+Y": "redo", "Shift+1": "fit" };
  /** These move things, or go from one thing to the next. */
  const KEPT = /^(?:Shift\+)?(?:Enter|Tab|Escape| |Arrow\w+)$/;

  /** The keys that go down together, by name. Letters count by their name, so it works on every keyboard. */
  function named({ key, code = "", ctrlKey, metaKey, altKey, shiftKey }) {
    let one = key;
    if (one.length === 1) {
      if (!/^[a-z0-9]$/i.test(one) && /^(Key|Digit)/.test(code) && (altKey || ctrlKey || metaKey || (shiftKey && code.startsWith("Digit")) || /^Key/.test(code))) one = code.slice(-1);
      one = one.toUpperCase();
    }
    return `${ctrlKey || metaKey ? "Ctrl+" : ""}${altKey ? "Alt+" : ""}${shiftKey && (/^[A-Z0-9]$/.test(one) || one.length > 1) ? "Shift+" : ""}${one}`;
  }
  /** Which action has this key. */
  const taker = (keys, key) => Object.keys(keys).find((id) => keys[id] === key) || (ALSO[key] && !Object.values(keys).includes(key) ? ALSO[key] : null);
  /** Give an action another key. When another action had it, the two change places. */
  function give(keys, id, key) {
    if (KEPT.test(key)) return { keys, no: true };
    const other = Object.keys(keys).find((one) => one !== id && keys[one] === key), next = { ...keys, [id]: key };
    if (other) next[other] = keys[id];
    return { keys: next, other };
  }

  /** "Shop > Database: saves" is an arrow in words: { from, to, name }, or null. */
  const LINE = /^(.+?)\s*(?:->|=>|\u2192|>)\s*([^:]+?)\s*(?::\s*(.*))?$/;
  function inWords(text) {
    const [, from, to, name = ""] = LINE.exec(text.trim()) || [];
    return from && to ? { from: from.trim(), to: to.trim(), name: name.trim() } : null;
  }

  function start(ed) {
    const { app, make, box, press, canvas } = ed, { say } = app, mac = /Mac|iPhone|iPad/.test(navigator.platform || "");
    const recall = () => { try { const own = JSON.parse(localStorage.getItem(SHELF)) || {}; return Object.fromEntries(Object.entries(FIRST).map(([id, key]) => [id, typeof own[id] === "string" ? own[id] : key])); } catch { return { ...FIRST }; } };
    let keys = recall(), clip = null;
    const remember = () => { const own = Object.fromEntries(Object.entries(keys).filter(([id, key]) => key !== FIRST[id])); try { if (Object.keys(own).length) localStorage.setItem(SHELF, JSON.stringify(own)); else localStorage.removeItem(SHELF); } catch { /* then they stay until the page closes */ } };
    const SHOWN = { ArrowLeft: "←", ArrowRight: "→", ArrowUp: "↑", ArrowDown: "↓", Delete: "Del", Ctrl: mac ? "⌘" : "Ctrl", Alt: mac ? "⌥" : "Alt", "-": "−" };
    const shown = (key) => key.split(/\+(?=.)/).map((one) => SHOWN[one] || one).join(" ");

    /* ---------- when an action works, and what it does ---------- */
    const some = () => ed.parts.length > 0, several = () => ed.parts.length > 1, only = (...kinds) => () => kinds.includes(ed.kind), stepped = () => ed.tool === "steps" && ed.step !== null;
    const outer = () => { const { parts, groups } = ed.sel, ways = [...groups.map(ed.upOf), ...parts.map((id) => ed.part(id).in)].map((id) => { const out = []; for (let at = id; at; at = ed.upOf(at)) out.push(at); return out; }); return ways[0]?.find((id) => ways.every((way) => way.includes(id))); };
    ed.outer = outer;
    const line = (how) => [several, () => ed.do("align", { how })], tool = (name) => [null, () => ed.use(name)];
    const inner = () => only("part")() && Boolean(ed.part(ed.sel.parts[0]).inside);
    const open = { path: () => ed.path.slice(0, -1) };
    const change = () => (ed.kind === "door" ? { picked: { links: [ed.sel.door] }, path: open.path(), keep: true } : { keep: true });
    /** New values for what is picked. */
    ed.set = (fields) => ed.do("set", fields, change());
    const DOES = {
      "tool-select": tool("select"), "tool-part": tool("part"), "tool-arrow": tool("arrow"), "tool-group": [null, () => (several() ? ed.around("group") : ed.use("group"))], "tool-steps": [null, () => ed.use(ed.tool === "steps" ? "select" : "steps")],
      delete: [() => some() || only("link", "door")() || stepped(), () => {
        if (stepped()) return ed.dropStep();
        if (ed.kind === "door") return ed.do("remove", {}, { picked: { links: [ed.sel.door] }, path: open.path() });
        return ed.do("remove");
      }],
      rename: [only("part", "group", "link", "door"), () => ed.rename()], twice: [some, () => ed.do("duplicate")],
      copy: [some, () => { clip = Acts.clip(ed.data, ed.path, ed.sel); ed.tell(say("edit_copied", { n: ed.parts.length })); ed.draw(); }],
      cut: [some, () => { clip = Acts.clip(ed.data, ed.path, ed.sel); ed.do("remove"); }],
      paste: [() => Boolean(clip), () => {
        const places = Object.values(clip.places), to = ed.menu?.at || ed.mouse, [x, y] = [0, 1].map((n) => Math.min(...places.map((one) => one[n])));
        ed.tool = "select"; ed.do("paste", { clip, dx: to ? to.x - x : 0, dy: to ? to.y - y : 0 });
      }],
      all: [() => Boolean(ed.seen), () => { ed.tool = "select"; ed.step = null; ed.pickParts(Object.keys(ed.source.parts)); ed.tell(null); ed.draw(); }],
      undo: [() => ed.past.length > 0, () => ed.undo()], redo: [() => ed.next.length > 0, () => ed.redo()],
      save: [() => !["", "saved", "left"].includes(app.saved().now), () => app.save()],
      group: [some, () => ed.around("group")], ungroup: [only("group"), () => ed.do("ungroup")], lift: [() => some() && Boolean(outer()), () => ed.do("out")],
      into: [() => some() && Object.keys(ed.source.groups || {}).length > 0, () => { ed.goal = !ed.goal; ed.tell(ed.goal ? say("edit_hint_into") : null); ed.draw(); }],
      parts: [only("group"), () => { ed.pick({ parts: ed.members(ed.sel.groups[0]) }); ed.draw(); }],
      in: [only("part"), () => ed.go([...ed.path, ed.sel.parts[0]])], out: [() => ed.path.length > 0, () => ed.go(ed.path.slice(0, -1), { parts: [ed.path.at(-1)] })],
      nest: [some, () => ed.around("nest")], hollow: [inner, () => ed.do("hollow", {}, { keep: true })], own: [() => ed.twins().length > 0, () => ed.do("own", {}, { picked: { parts: [ed.path.at(-1)] }, path: open.path(), keep: true })],
      left: line("left"), middle: line("middle"), right: line("right"), top: line("top"), centre: line("centre"), bottom: line("bottom"),
      across: [several, () => ed.do("spread", { how: "across" })], down: [several, () => ed.do("spread", { how: "down" })], tidy: [() => Boolean(ed.seen), () => ed.do("tidy", {}, { keep: true })],
      turn: [only("link"), () => ed.do("turn")], waits: [only("link", "door"), () => ed.set({ waits: theArrow().waits === false })],
      record: [null, () => { const at = ed.step; if (ed.tool !== "steps") ed.use("steps"); ed.step = at; ed.recording = true; ed.opened = false; ed.tell(null); ed.draw(); }],
      earlier: [stepped, () => ed.moveStep(-1)], later: [stepped, () => ed.moveStep(1)],
      details: [() => Boolean(ed.kind), () => { ed.details = !ed.details; ed.draw(); ed.reveal(); }], find: [null, () => app.openList(true, true)],
      look: [null, () => app.openCard(!app.cardOpen())], icon: [only("part"), () => { ed.tab = ed.details && ed.tab === "look" ? "facts" : "look"; ed.details = true; ed.sheet = "high"; ed.draw(); }], credits: [() => Credits.some(ed.data), () => app.openCredits()],
      night: [null, () => app.light(app.state.time === "night" ? "day" : "night")], fit: [null, () => ed.fit()], near: [() => ed.chosen().length > 0, () => ed.reveal(true)],
      "zoom-in": [null, () => ed.zoom(1.25)], "zoom-out": [null, () => ed.zoom(0.8)], ask: [null, () => openAsk()],
      here: [() => Boolean(ed.menu?.at), () => { const { x, y } = ed.menu.at; ed.add(x, y); }],
      more: [() => some() || only("part")(), () => { ed.adding = !ed.adding; ed.tell(ed.adding && ed.kind === "part" ? say("edit_hint_more") : null); ed.draw(); }],
    };
    const theArrow = ed.arrow = () => (ed.kind === "door" ? ed.link(ed.sel.door, ed.up) : ed.link(ed.sel.links[0]));
    const can = ed.can = (id) => !DOES[id][0] || Boolean(DOES[id][0]());
    const run = ed.act = (id) => { if (!can(id)) return; const { menu } = ed; DOES[id][1](); if (menu && ed.menu === menu) { ed.menu = null; ed.draw(); } };
    ed.key = (id) => (keys[id] ? shown(keys[id]) : "");
    const word = (id) => say(`act_${id.replace(/-/g, "_")}`);
    /** A button for an action of the table. */
    ed.does = (id, icon, { words, ...more } = {}) => press(id, words || word(id), icon, () => run(id), { hint: word(id), key: ed.key(id), off: !can(id), ...more });

    /* ---------- the bars ---------- */
    const top = make("header", { className: "edit-top" }), low = make("div", { className: "edit-low" }), told = make("p", { id: "edit-told", attributes: { role: "status" } }), menu = make("div", { id: "edit-menu", hidden: true, attributes: { role: "menu", "aria-label": say("edit_actions") } });
    const TOOLS = ["select", "part", "arrow", "group", "steps"];
    box.append(top, told, low, menu);
    /** Where people are: the drawing, and each box that they went into. The last name can be changed. */
    function trail() {
      const names = [ed.data.title || app.name, ...ed.path.map((id, n) => full(ed.at(ed.path.slice(0, n)).parts[id]).name || id)], last = names.length - 1, { thin } = ed.mode;
      ed.fields.title = (name) => { if (name && name !== names[last]) ed.do("title", { name }, { keep: true }); else ed.draw(); };
      return make("nav", { className: "edit-trail", attributes: { "aria-label": say("where_now") } },
        last ? ed.does("out", "up", { only: true }) : null,
        ...(thin ? [] : names.slice(0, -1).map((name, n) => [name, n]).filter(([, n]) => !n || n > last - 3).map(([name, n]) => press(`up-${n}`, name, null, () => ed.go(ed.path.slice(0, n), { parts: [ed.path[n]] }), { className: `step-up${!n && last > 3 ? " far" : ""}`, attributes: { "aria-label": say("up_to", { x: name }) } }))),
        make("input", { f: "title", type: "text", value: names[last], spellcheck: false, autocomplete: "off", size: Math.max(6, Math.min(thin ? 18 : 34, [...names[last]].length + 1)), attributes: { "aria-label": say("edit_title"), "data-was": names[last] } }));
    }
    const { full } = ed;
    /** What isn't in the file yet, and the one press that brings it there. */
    function saving() {
      const { now, words } = app.saved();
      if (!now) return [];
      if (now === "saved" || now === "left") return [make("small", { className: "edit-saved", textContent: say("edit_saved") })];
      if (now !== "clash") return [ed.does("save", "save", { only: ed.mode.thin, hint: words })];
      return [press("keep-mine", say("keep_mine"), "save", () => app.mine(), { hint: words }), press("keep-theirs", say("keep_theirs"), "undo", () => app.forget(), { hint: words })];
    }
    const tools = () => make("div", { className: "edit-tools", attributes: { role: "toolbar", "aria-label": say("edit_tools") } }, ...TOOLS.map((name) => press(`tool-${name}`, word(`tool-${name}`), { part: "box", steps: "walk" }[name] || name, () => { if (name === "group" && several()) return run("tool-group"); return ed.use(ed.tool === name ? "select" : name); }, { key: ed.key(`tool-${name}`), hint: word(`tool-${name}`), pressed: ed.tool === name, attributes: { "data-key": ed.finger ? undefined : ed.key(`tool-${name}`) || undefined } })));
    ed.panes.push(() => {
      const { thin } = ed.mode, covered = thin && (ed.carded || ed.tool === "steps");
      ed.put(top, make("div", { className: "edit-first" }, press("list", say("parts"), "list", () => {}, { only: thin, hint: word("find"), key: ed.key("find"), pressed: app.listed?.(), attributes: { "data-opens": "parts" } }), trail()), thin ? null : tools(),
        make("div", { className: "edit-ways" }, ...saving(), ed.does("ask", "find", { only: thin, words: say("edit_actions") }), ed.does("look", "theme", { only: thin }), press("done", say("edit_done"), null, () => ed.close(), { className: "main" })));
      ed.put(low, thin && !covered ? tools() : null,
        make("div", { className: "edit-past", hidden: thin && !ed.past.length && !ed.next.length }, ed.does("undo", "back1", { only: true }), ed.does("redo", "redo", { only: true })),
        Credits.some(ed.data) ? press("credits", Credits.line(ed.data), null, () => run("credits"), { className: "edit-credit", hint: word("credits") }) : null,
        make("div", { className: "edit-zoom" }, thin ? null : ed.does("night", app.state.time === "night" ? "day" : "night", { only: true }), ed.does("zoom-out", "less", { only: true }), press("fit", word("fit"), null, () => run("fit"), { only: true, key: ed.key("fit"), className: "see" }), ed.does("zoom-in", "more", { only: true })));
      const see = low.querySelector(".see");
      if (!see.firstChild) see.append(Buttons.sign("fit"), make("span", { className: "much" }));
      see.querySelector(".much").textContent = say("zoom_now", { n: Math.round(ed.view.k * 100) });
      const twins = ed.twins(), line = ed.told?.words || (twins.length ? say("edit_shared", { x: full(ed.up.parts[twins[0]]).name || twins[0] }) : !ed.seen ? say(ed.finger ? "edit_hint_empty_touch" : "edit_hint_empty") : "");
      told.hidden = !line;
      ed.put(told, make("span", { textContent: line }), ed.told?.undo ? press("told-undo", say("edit_undo"), null, () => ed.undo(), {}) : !ed.told && twins.length ? press("own", word("own"), null, () => run("own"), {}) : null);
      menus();
    });

    /* ---------- the menu: only what fits the thing under the hand ---------- */
    const MENU = {
      part: ["rename", "in", "icon", "-", "twice", "copy", "cut", "nest", "-", "group", "into", "lift", "-", "hollow", "delete"],
      many: ["group", "nest", "into", "lift", "tidy", "-", "twice", "copy", "cut", "-", "delete"],
      group: ["rename", "parts", "tidy", "-", "group", "into", "lift", "ungroup", "-", "twice", "copy", "cut", "-", "delete"],
      link: ["rename", "turn", "waits", "-", "delete"], door: ["rename", "waits", "out", "-", "delete"], none: ["here", "paste", "all", "tidy", "-", "look", "fit", "ask"],
    };
    ed.openMenu = ({ id, link, door, group } = {}, x = 0, y = 0) => {
      ed.drop(); ed.tool = "select"; ed.step = null; ed.opened = false; ed.adding = false; ed.goal = false;
      if (id) { if (!ed.parts.includes(id)) ed.pick({ parts: [id] }); } else if (link) ed.pick({ links: [link] }); else if (door) ed.pick({ door }); else if (group) { if (!ed.sel.groups.includes(group)) ed.pick({ groups: [group] }); } else ed.pick();
      ed.menu = { x, y, at: ed.paper(x, y) }; ed.tell(null); ed.draw();
      if (!ed.finger) menu.querySelector("button")?.focus({ preventScroll: true });
    };
    const called = (id) => (id === "in" && !inner() ? say("edit_make_inside") : id === "nest" && !several() ? say("edit_nest_one") : id === "group" && ed.kind !== "many" ? say("edit_new_around") : word(id));
    function menus() {
      menu.hidden = !ed.menu;
      if (!ed.menu) return;
      const list = MENU[ed.kind || "none"].filter((id) => id === "-" || can(id)).filter((id, n, all) => id !== "-" || (n && all[n - 1] !== "-" && n < all.length - 1));
      ed.put(menu, ...list.map((id, n) => (id === "-" ? make("hr", { attributes: { "data-k": n } }) : press(`menu-${id}`, called(id), null, () => run(id), { className: ["delete", "hollow"].includes(id) ? "bad" : "", attributes: { role: "menuitem" } }))));
      if (!ed.finger) for (const button of menu.querySelectorAll("button")) { const key = ed.key(button.dataset.a.slice(5)); if (key) button.append(make("kbd", { textContent: key })); }
      const { W, H } = ed.mode, w = menu.offsetWidth || 260, h = menu.offsetHeight || 40 * list.length;
      menu.style.left = `${Math.max(8, Math.min(ed.menu.x, W - w - 8))}px`; menu.style.top = `${Math.max(8, Math.min(ed.menu.y, H - h - 8))}px`;
    }
    addEventListener("pointerdown", (event) => { if (ed.on && ed.menu && !menu.contains(event.target) && !canvas.contains(event.target)) { ed.menu = null; ed.draw(); } }, true);

    /* ---------- all actions: look for one or for a part, press it, or give it another key ---------- */
    const list = make("div", { className: "ask-list" }), seek = make("input", { type: "text", spellcheck: false, autocomplete: "off", placeholder: say("edit_look_for"), attributes: { "aria-label": say("edit_look_for"), role: "combobox", "aria-expanded": "true" } }), note = make("p", { className: "ask-note", attributes: { role: "status" } }), shut = make("button", { type: "button", className: "x" }), ask = make("dialog", { id: "edit-ask", attributes: { "aria-label": say("edit_actions") } }, make("div", { className: "ask-top" }, Buttons.sign("find"), seek, Buttons.set(shut, "", "close")), list, note);
    shut.setAttribute("aria-label", say("close"));
    box.append(ask);
    let learning = null, at = 0, rows = [];
    function openAsk() { ed.stopWriting(true); ed.menu = null; seek.value = ""; learning = null; at = 0; ed.draw(); ask.showModal(); fill(); if (ed.finger) list.focus?.(); else seek.focus(); }
    ed.openAsk = openAsk;
    const closeAsk = () => { if (ask.open) ask.close(); canvas.focus({ preventScroll: true }); };
    /** Every part of every drawing, with the way to it. */
    function everyPart() {
      const out = [], dig = (source, path, names) => { for (const id of Object.keys(source.parts || {})) { const one = full(source.parts[id]); out.push({ id: [...path, id].join("-"), name: one.name || id, where: names.join(", "), go: () => { if (path.join() !== ed.path.join()) ed.go(path); ed.tool = "select"; ed.pick({ parts: [id] }); ed.draw(); ed.reveal(true); } }); if (one.inside && ed.data.inner?.[one.inside]) dig(ed.data.inner[one.inside], [...path, id], [...names, one.name || id]); } };
      dig(ed.data, [], []);
      return out;
    }
    /** An arrow in words, drawn. Boxes that aren't there yet come with it. */
    ed.drawLine = ({ from, to, name }) => {
      const { past } = ed, before = past.length, idOf = (words) => Object.keys(ed.source.parts || {}).find((id) => (ed.part(id).name || id).toLowerCase() === words.toLowerCase());
      const middle = () => { const { left, right, top: up, bottom } = ed.room(false), { x, y } = ed.paper((left + right) / 2, (up + bottom) / 2); return [x, y]; };
      const beside = (id) => { const one = ed.seen.sheet.boxes.get(id); return [one.right + 200, one.y + one.h / 2]; };
      ed.tool = "select"; ed.pick();
      let a = idOf(from), b = idOf(to);
      if (!a) { if (!ed.do("add", { name: from, at: middle() })) return; [a] = ed.sel.parts; }
      if (!b) { if (!ed.do("add", { name: to, at: beside(a) })) return; [b] = ed.sel.parts; }
      if (a !== b) ed.do("link", { from: a, to: b, name });
      if (past.length > before + 1) past.splice(before + 1);  // one line, so one Undo
      ed.draw(); ed.reveal();
    };
    function fill(say1 = "") {
      const text = seek.value.trim().toLowerCase(), fits = (words) => text.split(/\s+/).every((one) => words.toLowerCase().includes(one)), found = text ? everyPart().filter((one) => fits(one.name)) : [], nodes = [];
      rows = [];
      const row = (node, go, on = true) => { const n = rows.length; rows.push({ go, on }); node.dataset.row = n; node.classList.toggle("now", n === at); node.classList.toggle("off", !on); return node; };
      const line = inWords(seek.value);
      if (line) nodes.push(row(make("div", { className: "ask-row draws" }, make("button", { type: "button", className: "go" }, make("span", { textContent: say("edit_draw_line", { a: line.from, b: line.to, x: line.name }) }))), () => ed.drawLine(line)));
      if (found.length) nodes.push(make("h3", { textContent: say("parts") }), ...found.map((one) => row(make("div", { className: "ask-row" }, make("button", { type: "button", className: "go" }, make("span", { textContent: say.whole(one.name) }), one.where && make("small", { textContent: say("in_there", { x: one.where }) }))), one.go)));
      for (const [part, own] of Object.entries(TABLE)) {
        const mine = Object.keys(own).filter((id) => !text || fits(`${word(id)} ${say(`edit_in_${part}`)}`));
        if (!mine.length) continue;
        nodes.push(make("h3", { textContent: say(`edit_in_${part}`) }), ...mine.map((id) => row(make("div", { className: "ask-row" }, make("button", { type: "button", className: "go", textContent: word(id) }),
          ed.finger ? make("small", { textContent: { undo: say("edit_two_fingers"), redo: say("edit_three_fingers") }[id] || "" }) : make("button", { type: "button", className: learning === id ? "key learn" : "key", textContent: learning === id ? say("edit_new_key") : ed.key(id) || say("edit_add_key"), attributes: { "data-learn": id, "aria-label": say("edit_key_of", { x: word(id) }) } })), () => run(id), can(id))));
      }
      const own = Object.keys(FIRST).some((id) => FIRST[id] !== keys[id]);
      list.replaceChildren(...(nodes.length ? nodes : [make("p", { textContent: say("nothing") })]));
      note.replaceChildren(make("span", { textContent: say1 || say(learning ? "edit_press_key" : ed.finger ? "edit_hands" : "edit_keys_why", { x: learning && word(learning) }) }), ...(own && !learning && !ed.finger ? [make("button", { type: "button", className: "words", textContent: say("edit_first_keys"), onclick: () => { keys = { ...FIRST }; remember(); fill(say("edit_first_keys_done")); } })] : []));
      list.querySelector(".now")?.scrollIntoView({ block: "nearest" });
    }
    const take = (n) => { const one = rows[n]; if (!one) return; if (!one.on) return void fill(say("edit_pick_first")); closeAsk(); one.go(); };
    list.addEventListener("click", (event) => {
      const learn = event.target.closest("[data-learn]"), row = event.target.closest("[data-row]");
      if (learn) { learning = learning === learn.dataset.learn ? null : learn.dataset.learn; fill(); return void seek.focus(); }
      if (row) take(Number(row.dataset.row));
    });
    shut.addEventListener("click", closeAsk);
    ask.addEventListener("click", (event) => { if (event.target === ask) closeAsk(); });
    ask.addEventListener("cancel", (event) => { event.preventDefault(); if (learning) { learning = null; fill(); } else closeAsk(); });
    seek.addEventListener("input", () => { at = 0; fill(); });
    ask.addEventListener("keydown", (event) => {
      event.stopPropagation();
      if (learning) {
        event.preventDefault();
        if (["Control", "Shift", "Alt", "Meta"].includes(event.key)) return;
        if (event.key === "Escape") { learning = null; return void fill(); }
        const id = learning, key = named(event), { keys: now, other, no } = give(keys, id, key);
        if (no) return void fill(say("edit_key_kept"));
        keys = now; learning = null; remember(); ed.draw();
        return void fill(other ? say("edit_key_both", { k: shown(key), x: word(id), y: word(other), l: ed.key(other) || say("edit_no_key") }) : say("edit_key_now", { k: shown(key), x: word(id) }));
      }
      if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); at = Math.max(0, Math.min(rows.length - 1, at + (event.key === "ArrowDown" ? 1 : -1))); fill(); } else if (event.key === "Enter" && event.target === seek) { event.preventDefault(); take(at); } else if (event.key === "Escape") { event.preventDefault(); closeAsk(); }
    });

    /* ---------- the keyboard ---------- */
    const WAYS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    /** Escape goes back one thing at a time. */
    function back() {
      if (ed.drop()) return undefined;
      if (ed.menu) ed.menu = null; else if (ed.goal) ed.goal = false; else if (ed.recording) ed.recording = false; else if (ed.opened) ed.opened = false; else if (ed.step !== null) ed.step = null;
      else if (ed.tool !== "select") return ed.use("select"); else if (ed.kind) ed.pick(); else if (ed.path.length) return run("out");
      ed.from = null; ed.tell(null);
      return ed.draw();
    }
    // The editor hears a key before the page does, so the two never act together.
    addEventListener("keydown", (event) => {
      if (!ed.on || event.defaultPrevented) return;
      const typing = event.target.closest?.("input, textarea, select, dialog"), key = named(event);
      if (typing) {
        // In a field of the card, Enter takes the words and Escape puts the old ones back.
        const field = event.target.closest("#edit-card, .edit-top") && !event.isComposing && event.target;
        if (field && ["Enter", "Escape"].includes(event.key)) { if (event.key === "Escape") field.value = field.dataset.was || ""; event.preventDefault(); field.blur(); canvas.focus({ preventScroll: true }); }
        return;
      }
      if (ed.menu) {
        const all = [...menu.querySelectorAll("button")], n = all.indexOf(document.activeElement), by = { ArrowDown: 1, ArrowUp: -1 }[event.key];
        if (by) { event.preventDefault(); event.stopPropagation(); return void all[(n + by + all.length) % all.length]?.focus(); }
      }
      const pressed = event.target.closest?.("button, summary");
      if (pressed && (event.key === "Enter" || event.key === " ")) return void event.stopPropagation();
      event.stopPropagation();
      if (event.key === " ") { event.preventDefault(); if (!event.repeat) { ed.hand = true; ed.panned = false; canvas.classList.add("hand"); } return; }
      if (event.key === "Enter" && key === "Enter") { event.preventDefault(); return void ed.enter(event); }
      if (event.key === "Escape") { event.preventDefault(); return void back(); }
      const way = WAYS[key.replace("Shift+", "")];
      if (ed.tool === "steps" && way && way[0]) { event.preventDefault(); return void ed.walk(way[0]); }
      if (way) { event.preventDefault(); return void ed.nudge(...way, event.shiftKey); }
      const id = taker(keys, key);
      if (!id) return;
      event.preventDefault(); run(id);
    }, true);
    // Space and a pull moves the paper. Space alone presses what has the focus.
    addEventListener("keyup", (event) => { if (event.key !== " " || !ed.hand) return; ed.hand = false; canvas.classList.remove("hand"); if (!ed.panned) ed.enter(event); });
  }

  return { TABLE, FIRST, ALSO, named, taker, give, inWords, start };
})();
if (typeof module === "object") module.exports = Keys;
