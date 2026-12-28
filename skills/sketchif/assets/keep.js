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
    const { data, first } = read(page), { data: next, clashes } = mine ? Change.join(data, mine, prefer) : { data, clashes: [] };
    if (clashes.length) return { clashes };
    const all = edits(first, next), bare = page.replace(block("edits"), "");
    return { clashes, data: next, text: bare.replace(block("drawing"), (_, open, __, end) => open + inPage(next) + end + (all ? tag("edits") + inPage(all) + end : "")) };
  }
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
  const fine = (icon) => (typeof icon === "string" ? Paste.fits(icon) : icon?.copy !== undefined ? good({ copy: icon.copy }) : typeof icon?.shape === "string" ? /^[\d\s.,a-zA-Z-]*$/.test(icon.shape) : true);
  /** Other pages may reach what the browser remembers. So data from there has to look like ours: plain ids, and icons
   *  that are only shapes. */
  function safe(data) {
    const id = (one) => /^[a-z0-9][a-z0-9_-]*$/i.test(one), levels = [data, ...Object.values(data.inner || {})], names = (one) => ["parts", "groups", "runs"].flatMap((table) => Object.keys(one[table] || {}));
    const spot = ([name, at]) => id(name) && Array.isArray(at) && at.slice(0, 2).every(Number.isFinite);
    return levels.every((one) => names(one).every(id) && Object.keys(one.links || {}).every((key) => Change.LINK.test(key) && !/["'<>&]/.test(key.replace(" > ", ""))) && Object.entries(one.places || {}).every(spot))
      && Object.keys(data.inner || {}).every(id) && [data.look, ...Object.values(data.looks || {})].every((look) => !look || (Object.values(look.icons || {}).every(fine) && [look.rider, ...(look.riders || [])].every((rider) => !rider || good(rider)) && !Skin.problems(look).some(([key]) => key.startsWith("l_path"))));
  }
  /** What this browser remembers for this page, on top of what the file has now. Anything strange stays out. */
  function recall(data) {
    try {
      const mine = JSON.parse(localStorage.getItem(shelf()));
      if (!mine) return null;
      const now = mine.patch ? Change.join(data, mine, true).data : older(mine, data);
      return !Change.same(now, data) && safe(now) ? now : null;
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
  function remember(mine) {
    try { if (mine) localStorage.setItem(shelf(), JSON.stringify(mine)); else localStorage.removeItem(shelf()); return true; } catch { return false; }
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
  function start(app, source, filed) {
    const { say } = app, name = decodeURIComponent(address().split("/").at(-1)) || `${app.name}.html`;
    const direct = location.protocol === "file:" && "showOpenFilePicker" in self;
    let file = null, now = "", waiting = Promise.resolve(), queued = false, clash = "";
    const mine = () => edits(filed, app.newest);
    const say0 = { file: () => say(file ? "keep_again" : "keep_file", { x: name }), saved: () => say("keep_saved", { x: name }), web: () => say(location.protocol === "file:" ? "keep_old" : "keep_web"), lost: () => say("keep_lost"), other: () => say("keep_other", { x: name }), refused: () => say("keep_refused"), failed: () => say("keep_failed"), clash: () => say("keep_clash", { x: clash }) };

    const allowed = async (ask) => (await file.queryPermission(WRITE)) === "granted" || (ask && (await file.requestPermission(WRITE)) === "granted");
    /** One after the other, so that two quick changes can't meet in the file. What comes while one waits goes with it. */
    function write(prefer) {
      if (queued && !prefer) return waiting;
      queued = true;
      return (waiting = waiting.then(async () => {
        queued = false;
        const page = await (await file.getFile()).text(), sent = Change.copy(app.newest);
        if (!ours(page, { file: app.name }, filed)) { file = null; return tell("other"); }
        const { text, clashes } = written(page, edits(filed, sent), prefer);
        if (clashes.length) { clash = say.list(clashes.slice(0, 3).map((path) => path.join(" > "))); return tell("clash"); }
        // The browser writes beside the file and changes the two at the end. So a page that closes now leaves a whole file.
        const to = await file.createWritable();
        try { await to.write(text); await to.close(); } catch (error) { await to.abort?.().catch(() => {}); throw error; }
        filed = sent;
        const left = mine();
        remember(left);
        if (!left) tell("saved");
      }).catch(() => { queued = false; tell("failed"); }));
    }

    /** Something is new: keep it here at once, and write it into the file when that is allowed. */
    app.changed = async () => {
      const left = mine(), kept = remember(left);
      if (!left && !file) return tell("");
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
    const forget = app.forget = () => { remember(null); now = ""; location.reload(); };
    /** Ctrl+S: into the file where that works, and else a copy. */
    app.save = () => (direct ? connect() : copy());
    addEventListener("beforeunload", (event) => { if (now === "lost") event.preventDefault(); });

    /* What the page says about it, everywhere where people change something. */
    const press = (word, sign, action, main) => Buttons.set(Object.assign(document.createElement("button"), { type: "button", className: main ? "main" : "", onclick: action }), say(word), sign);
    function fill(box) {
      if (!now) return box.replaceChildren();
      const words = Object.assign(document.createElement("p"), { className: "small", textContent: say0[now]() }), row = Object.assign(document.createElement("div"), { className: "row" });
      if (direct && now !== "saved") row.append(press(now === "clash" ? "keep_mine" : "keep_in", "save", connect, true));
      if (now !== "saved" && (!direct || ["failed", "refused", "clash"].includes(now))) row.append(press("keep_copy", "export", copy, !direct));
      if (now !== "saved" && now !== "lost") row.append(press(now === "clash" ? "keep_theirs" : "keep_forget", "undo", forget));
      return box.replaceChildren(words, ...(row.children.length ? [row] : []));
    }
    function tell(next) { now = next; for (const box of document.querySelectorAll(".kept")) fill(box); app.told?.(); }
    app.kept = () => { const box = Object.assign(document.createElement("div"), { className: "kept" }); box.setAttribute("role", "status"); fill(box); return box; };
    /** For the editor: how it stands, in one word, and what a press does. */
    app.saved = () => ({ now, words: now ? say0[now]() : "" });
    if (mine()) now = direct ? "file" : "web";
    if (direct) store("readonly", (all) => all.get(address())).then((found) => { file = found || null; if (now) tell(now); }).catch(() => {});
  }

  return { edits, read, written, choices, same, ride, safe, ours, recall, start };
})();
if (typeof module === "object") module.exports = Keep;
