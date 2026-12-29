/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * What people change on the page stays. The page writes it into its own file where the browser allows it: Chrome
 * and Edge do, for a file on the computer, after one yes. Everywhere else it stays in the browser, and a
 * saved copy of the page carries it. Only the data is written, not the pictures: a page with changes draws itself
 * again when it opens. Beside the data stands what is new and the way back, for the script and for the
 * next write. */
const Keep = (() => {
  "use strict";
  const WRITE = { mode: "readwrite" };
  const tag = (id) => `<script type="application/json" id="${id}">`, block = (id) => new RegExp(`(${tag(id)})([^]*?)(<\\/script>)`);
  const inPage = (value) => JSON.stringify(value).replace(/[<\u2028\u2029]/g, (one) => `\\u${one.charCodeAt(0).toString(16).padStart(4, "0")}`);
  const same = (one, two) => (one.path ?? one.copy) === (two.path ?? two.copy);

  /** Every running icon that people can choose, each one once. */
  const choices = (...looks) => looks.flatMap((look) => [look?.rider, ...(look?.riders || [])]).filter(Boolean).reduce((all, one) => (all.some((other) => same(one, other)) ? all : [...all, one]), []);

  /** What is new between two states, and the way back. Null when they are the same. */
  function edits(was, now) { const patch = Change.between(was, now); return patch && { patch, was: Change.between(now, was) }; }
  /** What a page has: its data, and its data before anybody changed it there. */
  function read(page) {
    const data = JSON.parse(block("drawing").exec(page)[2]), found = block("edits").exec(page), old = found && JSON.parse(found[2]);
    return { data, first: old ? Change.apply(data, old.was) : data };
  }
  /** The text of a page with these changes in it. Somebody else may have changed the file since. Then both changes
   *  stay, and `clashes` has what both of them changed: nothing is written, or `mine` counts. */
  function written(page, mine, prefer = false) {
    const { data, first } = read(page), { data: next, clashes, lost } = mine ? Change.join(data, mine, prefer) : { data, clashes: [], lost: [] };
    if (clashes.length) return { clashes };
    const all = edits(first, next), bare = page.replace(block("edits"), "");
    return { clashes, lost, data: next, text: bare.replace(block("drawing"), (_, open, __, end) => open + inPage(next) + end + (all ? tag("edits") + inPage(all) + end : "")) };
  }
  /** A place of the data in the words of the drawing: the name of the box, the two ends of an arrow, or the word of the field. */
  function called(path, ...datas) {
    const TABLES = ["parts", "groups", "runs", "links", "places"], inner = path[0] === "inner" && path.length > 2, [table, id] = inner ? path.slice(2) : path;
    const levels = datas.map((data) => (inner ? data.inner?.[path[1]] : data)).filter(Boolean), name = (kind, key) => { const one = levels.map((level) => level[kind]?.[key]).find(Boolean); return (typeof one === "string" ? one : one?.name) || key; };
    if (table === "links" && id) return id.split(" #")[0].split(" > ").map((end) => name("parts", end)).join(" > ");
    if (!TABLES.includes(table) || !id) return path.at(-1);
    return name(table === "places" ? "parts" : table, id);
  }
  const names = (paths, ...datas) => [...new Set(paths.map((path) => called(path, ...datas)))];
  /** True when this text is a page of the same drawing. */
  function ours(text, about, data) {
    try {
      const { data: there, first } = read(text), ids = [...Object.keys(there.parts), ...Object.keys(first.parts)];
      return JSON.parse(block("looks").exec(text)[2]).file === about.file && (!ids.length || ids.some((id) => id in data.parts));
    } catch { return false; }
  }

  /* ---------- in this browser ---------- */
  const address = () => location.href.split(/[?#]/)[0], shelf = () => `sketchif ${address()}`;
  const good = (rider) => Boolean(rider) && !Skin.problems({ rider }).some(([key, { x = "" }]) => key.startsWith("l_rider") || (key.startsWith("l_path") && x === '"rider"'));
  const fine = (icon) => (typeof icon === "string" ? Paste.fits(icon) : icon?.copy === undefined || good({ copy: icon.copy }));
  /** Other pages may reach what the browser remembers. So data from there has to look like ours: plain ids, and icons
   *  that are only shapes. */
  function safe(data) {
    const id = (one) => /^[a-z0-9][a-z0-9_-]*$/i.test(one), levels = [data, ...Object.values(data.inner || {})], names = (one) => ["parts", "groups", "runs"].flatMap((table) => Object.keys(one[table] || {}));
    const spot = ([name, at]) => id(name) && Array.isArray(at) && at.slice(0, 2).every(Number.isFinite);
    return levels.every((one) => names(one).every(id) && Object.keys(one.links || {}).every((key) => Change.LINK.test(key) && !/["'<>&]/.test(key.replace(" > ", ""))) && Object.entries(one.places || {}).every(spot))
      && Object.keys(data.inner || {}).every(id) && [data.look, ...Object.values(data.looks || {})].every((look) => !look || (Object.values(look.icons || {}).every(fine) && [look.rider, ...(look.riders || [])].every((rider) => !rider || good(rider)) && !Skin.problems(look).some(([key]) => key.startsWith("l_path"))));
  }
  const idsOf = (data) => Object.keys(data.parts || {});
  /** True when this memory belongs to this drawing. Another one may stand at the same address by now. */
  const about = ({ ids }, data) => !ids?.length || !idsOf(data).length || ids.some((id) => id in data.parts);
  /** The same data without its icons and looks. */
  function bare({ look: _, looks: __, inner = {}, ...data }) {
    const plain = (one) => ({ ...one, parts: Object.fromEntries(Object.entries(one.parts || {}).map(([id, part]) => { const { icon: ___, icons: ____, ...rest } = typeof part === "string" ? { name: part } : part; return [id, rest]; })) });
    return { ...plain(data), inner: Object.fromEntries(Object.entries(inner).map(([id, one]) => [id, plain(one)])) };
  }
  let last = null;
  /** What this browser remembers for this page, on top of what the file has now: { data, clashes }. `clashes` has what
   *  somebody else changed in the file too, and then people choose. Anything strange stays out. A page that
   *  nobody can edit (`draws` is false) takes only icons, because it can't draw the rest. */
  function recall(data, draws = true) {
    try {
      const text = localStorage.getItem(shelf()), mine = JSON.parse(text);
      if (!mine || !about(mine, data)) return null;
      const now = mine.patch ? Change.join(data, mine, true).data : older(mine, data);
      if (Change.same(now, data)) { localStorage.removeItem(shelf()); return null; }
      if (!safe(now) || (!draws && !Change.same(bare(now), bare(data)))) return null;
      last = text;
      return { data: now, clashes: [...new Set([...(mine.clashes || []), ...(mine.patch ? names(Change.join(data, mine).clashes, data, now) : [])])] };
    } catch { return null; }
  }
  /** Before 1.0, only the icons stayed in the browser, in a form of their own. */
  function older({ rider, riders = [], icons = {}, worn = {} }, before) {
    const data = Change.copy(before);
    if (Object.keys(icons).length) data.look = { ...data.look, icons: { ...data.look?.icons, ...icons } };
    for (const [place, now] of Object.entries(worn)) {
      const cut = place.indexOf("/"), source = cut ? data.inner?.[place.slice(0, cut)] : data, id = place.slice(cut + 1), part = source?.parts?.[id];
      if (part === undefined) continue;
      const { icon: _, icons: __, ...rest } = typeof part === "string" ? { name: part } : part;
      source.parts[id] = { ...rest, ...now };
    }
    if (rider) ride(data, rider, riders);
    return Change.copy(data);
  }
  /** Another running icon, in every look of the drawing. Those that ran before can be chosen again. */
  function ride(data, rider, more = [], without = null) {
    const others = choices(data.look, { riders: more }).filter((one) => !same(one, rider) && !(without && same(one, without))).slice(-Rules.mostRiders);
    data.look = { ...data.look, rider, riders: others };
    for (const look of Object.values(data.looks || {})) look.rider = rider;
  }
  /** Keep what is new since the file. Another tab with the same page may have put its own things there: they stay too. */
  function remember(mine, filed, clashes = []) {
    try {
      const there = localStorage.getItem(shelf()), other = there && there !== last ? JSON.parse(there) : null;
      if (other?.patch && about(other, filed)) {
        const theirs = Change.join(filed, other, true).data, both = mine ? Change.join(theirs, mine, true).data : theirs;
        if (safe(both)) mine = edits(filed, both);
      }
      last = mine && JSON.stringify({ ...mine, ids: idsOf(filed), ...(clashes.length ? { clashes } : {}) });
      if (last) localStorage.setItem(shelf(), last); else localStorage.removeItem(shelf());
      return true;
    } catch { return false; }
  }
  /** The file that people chose, kept for the next visit. */
  const store = (mode, action) => new Promise((done, fail) => {
    const ask = indexedDB.open("sketchif", 1);
    ask.onupgradeneeded = () => ask.result.createObjectStore("files");
    ask.onerror = () => fail(ask.error);
    ask.onsuccess = () => {
      const base = ask.result, all = base.transaction("files", mode);
      all.oncomplete = () => { base.close(); done(found.result); };
      all.onerror = all.onabort = () => { base.close(); fail(all.error); };
      let found;
      try { found = action(all.objectStore("files")); } catch (error) { all.abort(); fail(error); }
    };
  });

  /* ---------- the page ---------- */
  /** `filed` is the data as the file has it, before this browser adds what it remembers. */
  function start(app, source, filed, memory) {
    const { say } = app, name = decodeURIComponent(address().split("/").at(-1)) || `${app.name}.html`;
    const direct = location.protocol === "file:" && "showOpenFilePicker" in self;
    let file = null, now = "", waiting = Promise.resolve(), queued = false, both = memory?.clashes || [], left = [];
    // The page draws what the browser remembers a moment later. It counts from the start.
    let newest = () => memory?.data || app.newest;
    const mine = () => edits(filed, newest()), few = (list) => say.list(list.slice(0, 3));
    const say0 = { file: () => say(file ? "keep_again" : "keep_file", { x: name }), saved: () => say("keep_saved", { x: name }), web: () => say(location.protocol === "file:" ? "keep_old" : "keep_web"), lost: () => say("keep_lost"), other: () => say("keep_other", { x: name }), refused: () => say("keep_refused"), failed: () => say("keep_failed"), clash: () => say("keep_clash", { x: few(both) }), left: () => say("keep_left", { x: few(left) }) };

    const allowed = async (ask) => (await file.queryPermission(WRITE)) === "granted" || (ask && (await file.requestPermission(WRITE)) === "granted");
    /** One after the other, so that two quick changes can't meet in the file. What comes while one waits goes with it. */
    function write(prefer) {
      if (queued && !prefer) return waiting;
      queued = true;
      return (waiting = waiting.then(async () => {
        queued = false;
        const page = await (await file.getFile()).text(), sent = Change.copy(app.newest);
        if (!ours(page, { file: app.name }, filed)) { file = null; return tell("other"); }
        const { text, clashes, lost } = written(page, edits(filed, sent), prefer);
        if (clashes.length) { both = names(clashes, sent, filed); return tell("clash"); }
        // The browser writes beside the file and changes the two at the end. So a page that closes now leaves a whole file.
        const to = await file.createWritable();
        try { await to.write(text); await to.close(); } catch (error) { await to.abort?.().catch(() => {}); throw error; }
        filed = sent; both = []; left = names(lost, sent);
        const more = mine();
        remember(more, filed);
        if (!more) tell(left.length ? "left" : "saved");
      }).catch(() => { queued = false; tell("failed"); }));
    }

    /** Something is new: keep it here at once, and write it into the file when that is allowed. */
    app.changed = async () => {
      newest = () => app.newest;
      const more = mine(), kept = remember(more, filed, now === "clash" ? both : []);
      if (!more && !file) return tell("");
      if (now === "clash") return tell("clash");
      if (!direct) return tell(kept ? "web" : "lost");
      try { if (file && await allowed(navigator.userActivation?.isActive)) return await write(); } catch { /* people have to press the button */ }
      tell("file");
    };
    async function connect() {
      try {
        if (!file) {
          const [chosen] = await showOpenFilePicker({ id: "sketchif", types: [{ description: "sketchif", accept: { "text/html": [".html", ".htm"] } }] });
          if (!ours(await (await chosen.getFile()).text(), { file: app.name }, filed)) return tell("other");
          file = chosen;
          store("readwrite", (all) => all.put(file, address())).catch(() => {});
        }
        if (!await allowed(true)) return tell("refused");
      } catch (error) { return tell(error?.name === "AbortError" || file ? "file" : "failed"); }
      await write(now === "clash");
    }
    const copy = () => Saver.give(new Blob([written(source, mine(), true).text], { type: "text/html" }), name);
    const forget = app.forget = () => { try { localStorage.removeItem(shelf()); } catch { /* there is none */ } now = ""; location.reload(); };
    /** Both changed the same, and the page is on the web: what people have here counts from now on. */
    app.mine = () => { if (direct) return connect(); both = []; now = ""; return app.changed(); };
    /** Ctrl+S: into the file where that works, and else a copy. */
    app.save = () => (direct ? connect() : copy());
    addEventListener("beforeunload", (event) => { if (now === "lost") event.preventDefault(); });

    /* What the page says about it, everywhere where people change something. */
    const press = (word, sign, action, main) => Buttons.set(Object.assign(document.createElement("button"), { type: "button", className: main ? "main" : "", onclick: action }), say(word), sign);
    function fill(box) {
      if (!now) return box.replaceChildren();
      const words = Object.assign(document.createElement("p"), { className: "small", textContent: say0[now]() }), row = Object.assign(document.createElement("div"), { className: "row" });
      const done = ["saved", "left"].includes(now), two = now === "clash";
      if (two) row.append(press("keep_mine", "save", app.mine, true)); else if (direct && !done) row.append(press("keep_in", "save", connect, true));
      if (!done && !two && (!direct || ["failed", "refused"].includes(now))) row.append(press("keep_copy", "export", copy, !direct));
      if (!done && now !== "lost") row.append(press(now === "clash" ? "keep_theirs" : "keep_forget", "undo", forget));
      return box.replaceChildren(words, ...(row.children.length ? [row] : []));
    }
    function tell(next) { now = next; for (const box of document.querySelectorAll(".kept")) fill(box); app.told?.(); }
    app.kept = () => { const box = Object.assign(document.createElement("div"), { className: "kept" }); box.setAttribute("role", "status"); fill(box); return box; };
    /** For the editor: how it stands, in one word, and what a press does. */
    app.saved = () => ({ now, words: now ? say0[now]() : "" });
    if (memory) now = both.length ? "clash" : direct ? "file" : "web";
    if (direct) store("readonly", (all) => all.get(address())).then((found) => { file = found || null; if (now) tell(now); }).catch(() => {});
  }

  return { edits, read, written, choices, same, ride, safe, ours, recall, remember, start };
})();
if (typeof module === "object") module.exports = Keep;
