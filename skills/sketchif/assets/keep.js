/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * Icons that people choose or paste stay. The page writes them into its own file where the browser allows it:
 * Chrome and Edge do, for a file on the computer, after one yes. Everywhere else they stay in the
 * browser, and a saved copy of the page carries them. Only the icons are written, nothing else. */
const Keep = (() => {
  "use strict";
  const WRITE = { mode: "readwrite" };
  const block = (id) => new RegExp(`(<script type="application/json" id="${id}">)([^]*?)(<\\/script>)`);
  const inPage = (value) => JSON.stringify(value).replace(/[<\u2028\u2029]/g, (one) => `\\u${one.charCodeAt(0).toString(16).padStart(4, "0")}`);
  const same = (one, two) => (one.path ?? one.copy) === (two.path ?? two.copy);
  const none = () => ({ rider: null, riders: [], icons: {}, worn: {} });
  const some = ({ rider, icons, worn }) => Boolean(rider || Object.keys(icons).length || Object.keys(worn).length);

  /** Every running icon that people can choose, each one once. */
  const choices = (...looks) => looks.flatMap((look) => [look?.rider, ...(look?.riders || [])]).filter(Boolean).reduce((all, one) => (all.some((other) => same(one, other)) ? all : [...all, one]), []);

  /** Put the changes into the data of a drawing and into the looks of its page. `worn` has the icon of
   *  each part, by "drawing/part", and the big drawing has no name. */
  function apply({ rider, riders, icons, worn }, data, about) {
    if (Object.keys(icons).length) data.look = { ...data.look, icons: { ...data.look?.icons, ...icons } };
    for (const [place, now] of Object.entries(worn)) {
      const cut = place.indexOf("/"), source = cut ? data.inner?.[place.slice(0, cut)] : data, id = place.slice(cut + 1), part = source?.parts?.[id];
      if (part === undefined) continue;
      const { icon: _, icons: __, ...rest } = typeof part === "string" ? { name: part } : part;
      source.parts[id] = { ...rest, ...now };
    }
    if (!rider) return;
    const first = about.looks[0].look, others = [...choices(first), ...riders].filter((one, n, all) => !same(one, rider) && all.findIndex((other) => same(one, other)) === n).slice(-Rules.mostRiders);
    data.look = { ...data.look, rider, riders: others };
    for (const look of Object.values(data.looks || {})) look.rider = rider;
    about.looks = about.looks.map(({ id, look }, n) => ({ id, look: { ...look, rider, ...(n ? {} : { riders: others }) } }));
  }

  /** The text of the page with the changes inside. */
  function written(page, changes) {
    const [data, about] = ["drawing", "looks"].map((id) => JSON.parse(block(id).exec(page)[2]));
    apply(changes, data, about);
    return Object.entries({ drawing: data, looks: about }).reduce((text, [id, value]) => text.replace(block(id), (_, open, __, end) => open + inPage(value) + end), page);
  }
  /** True when this text is a page of the same drawing. */
  function ours(text, about, data) {
    try { return JSON.parse(block("looks").exec(text)[2]).file === about.file && Object.keys(JSON.parse(block("drawing").exec(text)[2]).parts).some((id) => id in data.parts); } catch { return false; }
  }

  /* ---------- in this browser ---------- */
  const address = () => location.href.split(/[?#]/)[0], shelf = () => `sketchif ${address()}`;
  const good = (rider) => Boolean(rider) && !Skin.problems({ rider }).some(([key, { x = "" }]) => key.startsWith("l_rider") || (key.startsWith("l_path") && x === '"rider"'));
  /** What this browser remembers for this page. Anything strange stays out. */
  function recall() {
    try {
      const { rider, riders, icons, worn } = { ...none(), ...JSON.parse(localStorage.getItem(shelf())) };
      const fine = ([, icon]) => (typeof icon === "string" ? Paste.fits(icon) : good({ copy: icon?.copy }));
      return { rider: good(rider) ? rider : null, riders: riders.filter(good), icons: Object.fromEntries(Object.entries(icons).filter(fine)), worn };
    } catch { return none(); }
  }
  function remember(changes) {
    try { if (changes) localStorage.setItem(shelf(), JSON.stringify(changes)); else localStorage.removeItem(shelf()); return true; } catch { return false; }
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
  function start(app, source) {
    const { say } = app, name = decodeURIComponent(address().split("/").at(-1)) || `${app.name}.html`;
    const direct = location.protocol === "file:" && "showOpenFilePicker" in self;
    let file = null, now = "", waiting = Promise.resolve();
    const say0 = { file: () => say(file ? "keep_again" : "keep_file", { x: name }), saved: () => say("keep_saved", { x: name }), web: () => say(location.protocol === "file:" ? "keep_old" : "keep_web"), lost: () => say("keep_lost"), other: () => say("keep_other", { x: name }), refused: () => say("keep_refused"), failed: () => say("keep_failed") };

    const allowed = async (ask) => (await file.queryPermission(WRITE)) === "granted" || (ask && (await file.requestPermission(WRITE)) === "granted");
    /** One after the other, so that two quick changes can't meet in the file. */
    const write = () => (waiting = waiting.then(async () => {
      const page = await (await file.getFile()).text();
      if (!ours(page, { file: app.name }, app.data)) { file = null; return tell("other"); }
      const to = await file.createWritable();
      try { await to.write(written(page, app.changes)); await to.close(); } catch (error) { await to.abort?.().catch(() => {}); throw error; }
      remember(null);
      tell("saved");
    }).catch(() => tell("failed")));

    /** Something is new: keep it here at once, and write it into the file when that is allowed. */
    app.changed = async () => {
      const kept = remember(app.changes);
      if (!direct) return tell(kept ? "web" : "lost");
      try { if (file && await allowed(navigator.userActivation?.isActive)) return await write(); } catch { /* people have to press the button */ }
      tell("file");
    };
    async function connect() {
      try {
        if (!file) {
          const [chosen] = await showOpenFilePicker({ id: "sketchif", types: [{ description: "sketchif", accept: { "text/html": [".html", ".htm"] } }] });
          if (!ours(await (await chosen.getFile()).text(), { file: app.name }, app.data)) return tell("other");
          file = chosen;
          store("readwrite", (all) => all.put(file, address())).catch(() => {});
        }
        if (!await allowed(true)) return tell("refused");
      } catch (error) { return tell(error?.name === "AbortError" ? "file" : file ? "file" : "failed"); }
      await write();
    }
    const copy = () => Saver.give(new Blob([written(source, app.changes)], { type: "text/html" }), name);
    const forget = () => { remember(null); location.reload(); };

    /* What the page says about it, everywhere where people change an icon. */
    const press = (word, sign, action, main) => Buttons.set(Object.assign(document.createElement("button"), { type: "button", className: main ? "main" : "", onclick: action }), say(word), sign);
    function fill(box) {
      const words = Object.assign(document.createElement("p"), { className: "small", textContent: say0[now]() }), row = Object.assign(document.createElement("div"), { className: "row" });
      if (direct && now !== "saved") row.append(press("keep_in", "save", connect, true));
      if (now !== "saved" && (!direct || ["failed", "refused"].includes(now))) row.append(press("keep_copy", "export", copy, !direct));
      if (now !== "saved" && now !== "lost") row.append(press("keep_forget", "undo", forget));
      box.replaceChildren(words, ...(row.children.length ? [row] : []));
    }
    function tell(next) { now = next; for (const box of document.querySelectorAll(".kept")) fill(box); }
    app.kept = () => { const box = Object.assign(document.createElement("div"), { className: "kept" }); box.setAttribute("role", "status"); if (now) fill(box); return box; };
    if (some(app.changes)) now = direct ? "file" : "web";
    if (direct) store("readonly", (all) => all.get(address())).then((found) => { file = found || null; if (now) tell(now); }).catch(() => {});
  }

  return { none, some, choices, same, apply, written, ours, recall, start };
})();
if (typeof module === "object") module.exports = Keep;
