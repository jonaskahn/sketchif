/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 jonaskahn
 *
 * The Export card: a picture, a video of the run, or a file for another tool, all in the look that
 * people see. */
const Export = (() => {
  "use strict";
  // In a frame of another page, the browser may refuse to save files.
  const framed = (() => { try { return self !== top; } catch { return true; } })();

  function start(app) {
    const { $, say, state, camera } = app, card = $("exporter");
    const value = (name) => card.querySelector(`input[name="${name}"]:checked`).value;
    const colours = () => app.colours(value("when"));

    /* ---------- the picture ---------- */
    const picture = (more = {}) => Saver.picture({ svg: app.view, colours: colours(), fonts: app.fonts, all: value("what") === "all", seen: app.seen, stage: { w: $("stage").clientWidth, h: $("stage").clientHeight }, large: app.suited.big, ...more });
    let shown = "";
    function preview() {
      URL.revokeObjectURL(shown);
      const text = picture(), [, w, h] = /width="([\d.]+)" height="([\d.]+)"/.exec(text);
      shown = URL.createObjectURL(new Blob([text], { type: "image/svg+xml" }));
      $("look-first").src = shown;
      $("look-size").textContent = say("size", { x: say.list([app.raw.name, say(value("when"))]), w: Math.round(w), h: Math.round(h) });
    }

    /* ---------- the run as a video ---------- */
    let film = null, making = null;
    /** The left side shows the picture, the film while it is made, or the finished video. */
    function reel(now) {
      making?.abort(); making = null;
      if (now !== "done") { if (film) URL.revokeObjectURL(film.url); film = null; $("film-done").removeAttribute("src"); }
      $("look-first").hidden = Boolean(now); $("film-now").hidden = now !== "now"; $("reel").hidden = now !== "now"; $("film-done").hidden = now !== "done";
      Buttons.set($("film"), now === "now" ? say("stop") : now === "done" ? say("save_film", { x: film.ending.toUpperCase() }) : say("film"), { now: "stop", done: "save" }[now] || "video");
      $("film").classList.toggle("main", now === "done");
    }
    async function shoot(slowly) {
      reel("now");
      const stopper = making = new AbortController(), { look, suited } = app, old = app.drawing.about(), here = app.at, at = camera.now, all = app.whole(), was = app.running;
      const told = (part) => { $("reel").firstChild.style.width = `${part * 100}%`; $("look-size").textContent = say("filming", { n: Math.round(part * 100) }); };
      const c = colours(), shape = value("shape");
      let moved = false;
      /** The drawing that is open now, as the film needs it. */
      const scene = () => {
        const { home } = camera, path = app.at, { drawing } = app, place = app.places.get(path), { run } = drawing, heads = app.view.querySelector(".heads");
        return {
          id: `${path}|${run.id}`, path, home, kind: old.view, area: { x: home.x - 1600, y: home.y - 1600, w: home.w + 3200, h: home.h + 3200 }, top: Number(heads?.dataset.top || 0),
          name: path === here ? run.name : Nest.trail(app.places, path).slice(1).map(app.nameOf).join(" › "),
          run: {
            name: path === here ? run.name : app.nameOf(place), question: app.source.question || "", seconds: [...drawing.seconds], last: drawing.last, stops: drawing.walked.end !== null,
            // The page opens this drawing again after a smaller one, so these ask for the one that is open.
            where: (...now) => app.drawing.where(...now), more: (i) => app.drawing.more(i),
            words(i, early) {
              if (early) app.drawing.plain(i);
              return { rows: $("say").classList.contains("several") ? [...$("say").children].map((one) => ({ number: one.firstChild.textContent, say: one.lastChild.textContent.trim() })) : null, number: $("nth").textContent.split(" /")[0], say: $("say").textContent, real: $("real").textContent };
            },
            pose(i, state) { app.goal = null; app.drawing.pose(i, state); return app.goal?.(shape === "tall"); },
            inside: (i) => app.insides(i), box: (one) => app.spotOf(one.part),
          },
        };
      };
      const open = (path, run) => { moved = true; app.show(path, { view: old.view, run, index: -1, chosen: null, off: [] }); };
      const stage = {
        first: scene,
        open(one) { open(one.path, one.run); return scene(); },
        back(one) { open(one.path, one.id.split("|")[1]); },
        done() {
          if (moved) app.show(here, { ...old, off: [] }); else app.drawing.pose(old.index, null);
          if (old.chosen) app.drawing.choose(old.chosen, true);
          app.running = was; camera.go(at, true); if (all) camera.fit(true);
        },
      };
      const snap = ({ area }, more) => {
        const still = (one) => picture({ all: false, seen: area, stage: area, still: one }), { level, k, open: into, bare } = more, one = { level, k, open: into, bare };
        return app.view.querySelector(".heads") ? [still({ ...one, only: "rest" }), still({ ...one, only: "heads", down: true })] : [still(one)];
      };
      $("saved").textContent = ""; told(0);
      app.running = false;
      try {
        const made = await Film.make({
          canvas: $("film-now"), shape, follow: $("film-follow").checked, stage, size: 1.1 * suited.big, names: app.names, pace: look.pace, snap, look, c, big: suited.big,
          title: app.data.title || "", logo: Wear.logoOf(look), credit: Wear.credits(look, app.source), bar: look.bar === "ink", signal: stopper.signal, told, slowly,
        });
        if (stopper.signal.aborted) return;
        film = { ...made, url: URL.createObjectURL(made.blob) };
        reel("done");
        $("film-done").src = film.url; $("film-done").play().catch(() => {});
        $("look-size").textContent = say("filmed", { s: Math.round(made.seconds), w: made.w, h: made.h, m: Number((made.blob.size / 1e6).toFixed(1)) });
      } catch (error) {
        if (stopper.signal.aborted) return;
        reel(null); preview();
        $("saved").textContent = say(error?.code === "cant_film" ? "cant_film" : "film_failed");
      }
    }
    app.shoot = shoot;
    $("film").addEventListener("click", () => { if (making) { reel(null); preview(); } else if (film) save("film"); else shoot(); });
    $("film-done").addEventListener("click", () => { const video = $("film-done"); if (video.paused) video.play(); else video.pause(); });
    // A frame that may not show videos keeps the last picture of the film.
    $("film-done").addEventListener("error", () => { if (film && $("film-done").src) { $("film-done").hidden = true; $("film-now").hidden = false; } });

    /** The video follows the choice under Inside, and says so before people wait for it. */
    function inside() {
      const all = app.drawing.run ? app.arrivals() : [], how = app.dives(), count = (answer) => all.filter((one) => one.answer === answer).length;
      $("film-inside").hidden = !all.length;
      const said = say.list([["film_in", count("go")], ["film_by", count("pass")]].filter(([, n]) => n).map(([word, n]) => say(word, { n })));
      const own = say.sentences([said && say("film_own", { x: said }), count(null) && say("film_none", { n: count(null) })]);
      $("film-inside").textContent = typeof how === "object" ? own : say({ ask: "film_ask", always: "film_go", pass: "film_pass" }[how]);
    }

    /* ---------- files ---------- */
    /** The data as people see it now: their times, their theme, and who sees it where. */
    function data() {
      const now = app.asPlayed(app.data);
      if (app.changes.rider) Keep.apply({ ...Keep.none(), rider: app.changes.rider, riders: app.changes.riders }, now, { looks: app.looks });
      const { look: first, looks, ...source } = now, id = state.theme, next = { ...source, audience: { who: state.who, where: state.where } };
      const given = id === "#first" ? first : looks?.[id], others = { ...looks };
      if (id !== "#first") { delete others[id]; if (first && Object.keys(first).length) others[others.first ? "first-1" : "first"] = first; }
      const kept = { icons: first?.icons, fonts: given?.fonts }, { rider } = app.changes, moves = { ...(rider ? { rider } : {}), ...(first?.riders ? { riders: first.riders } : {}) };
      next.look = app.edited[id] ? { ...app.edited[id], ...kept, ...moves } : { ...given, icons: first?.icons, ...moves };
      if (Object.keys(others).length) next.looks = others;
      return JSON.stringify(next, null, 2);
    }
    /** The open drawing and the smaller ones inside it, for a file of another tool. The open one comes
     *  first there and has nothing around it. */
    function others(kind) {
      const scenes = JSON.parse($("scenes").textContent), { id: here } = app.places.get(app.at), below = [];
      const down = (one) => { for (const { inside } of Object.values(one.parts)) if (inside && !below.includes(inside)) { below.push(inside); down(app.data.inner[inside]); } };
      const source = here === null ? app.data : { format: 1, title: app.places.get(app.at).name, ...app.data.inner[here], times: app.data.times, audience: app.data.audience, language: app.data.language };
      down(source);
      const inner = Object.fromEntries(Object.keys(app.data.inner || {}).filter((id) => below.includes(id)).map((id) => [id, app.data.inner[id]]));
      const levels = [{ id: null, source: below.length ? { ...source, inner } : source, scene: { ...scenes[here ?? ""], doors: [] } }];
      for (const [id, one] of Object.entries(inner)) {
        const doors = scenes[id].doors.map((door) => (door.up === here ? { ...door, up: null } : door)).filter(({ up }) => up === null || up in inner);
        levels.push({ id, source: one, scene: { ...scenes[id], doors } });
      }
      return Others[kind](levels, { ...app.look, icons: app.data.look?.icons || {} }, colours());
    }
    /** The entry that people see in a view with a table of its own, like one of two plans. */
    const shownItem = (about) => new Map(about.items).get(about.view);
    async function save(kind) {
      const about = app.drawing.about(), tool = { drawio: "drawio", excalidraw: "excalidraw", mmd: "mermaid" }[kind], all = tool || ["json", "look"].includes(kind);
      const name = [app.name, app.at.replaceAll("/", "-"), all || about.view === "map" ? "" : `${shownItem(about) ?? about.run}-${about.view}`].filter(Boolean).join("-"), file = `${name}.${{ look: "look.json", film: film?.ending, mmd: $("levels-too").hidden ? "mmd" : "md" }[kind] || kind}`;
      const text = {
        svg: picture, json: data, look: () => JSON.stringify(app.raw, null, 2),
      }[kind]?.() ?? (tool && others(tool));
      try {
        if (framed && all) {
          await navigator.clipboard.writeText(text);
          $("saved").textContent = say({ drawio: "copied_drawio", excalidraw: "copied_excalidraw", mmd: "copied_mmd" }[kind] || "copied_file");
          return;
        }
        Saver.give(kind === "film" ? film.blob : kind === "png" ? await Saver.png(picture()) : new Blob([text], { type: kind === "svg" ? "image/svg+xml" : "text/plain" }), file);
        $("saved").textContent = say.sentences([say("saved", { x: file }), framed && say("maybe_not")]);
      } catch { $("saved").textContent = say("save_failed"); }
    }

    /* ---------- the card ---------- */
    $("export").addEventListener("click", () => {
      app.drawing.halt(); app.byHand?.(); reel(null);
      $("as-video").hidden = !app.drawing.run || Views.of(app.drawing.about().view).runs === false;
      $("levels-too").hidden = ![...app.places.values()].some((place) => place.up === app.at && place.path);
      inside();
      card.querySelector(`input[name="when"][value="${state.time}"]`).checked = true;
      $("saved").textContent = "";
      card.showModal();
      preview();
    });
    for (const input of card.querySelectorAll('input[name="what"], input[name="when"]')) input.addEventListener("change", () => { reel(null); preview(); });
    for (const input of card.querySelectorAll('input[name="shape"], #film-follow')) input.addEventListener("change", () => { if (making || film) { reel(null); preview(); } });
    for (const button of card.querySelectorAll("[data-save]")) button.addEventListener("click", () => save(button.dataset.save));
    card.addEventListener("close", () => reel(null));
    card.addEventListener("click", (event) => { if (event.target === card) card.close(); });
  }

  return { start };
})();
