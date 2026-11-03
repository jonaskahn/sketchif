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
    const picture = (more = {}) => Saver.picture({ svg: app.view, look: app.look, colours: colours(), fonts: app.fonts, all: value("what") === "all", seen: app.seen, stage: { w: $("stage").clientWidth, h: $("stage").clientHeight }, large: app.suited.big, ...more });
    let shown = "";
    function preview() {
      URL.revokeObjectURL(shown);
      const text = picture(), [, w, h] = /width="([\d.]+)" height="([\d.]+)"/.exec(text);
      shown = URL.createObjectURL(new Blob([text], { type: "image/svg+xml" }));
      $("look-first").src = shown;
      $("look-size").textContent = say("size", { x: `${app.raw.name}, ${say(value("when"))}`, w: Math.round(w), h: Math.round(h) });
    }

    /* ---------- the run as a video ---------- */
    let film = null, making = null;
    /** The left side shows the picture, the film while it is made, or the finished video. */
    function reel(now) {
      making?.abort(); making = null;
      if (now !== "done") { if (film) URL.revokeObjectURL(film.url); film = null; $("film-done").removeAttribute("src"); }
      $("look-first").hidden = Boolean(now); $("film-now").hidden = now !== "now"; $("reel").hidden = now !== "now"; $("film-done").hidden = now !== "done";
      $("film").textContent = now === "now" ? say("stop") : now === "done" ? say("save_film", { x: film.ending.toUpperCase() }) : say("film");
      $("film").classList.toggle("main", now === "done");
    }
    async function shoot(slowly) {
      reel("now");
      const stopper = making = new AbortController(), { drawing, look, suited } = app, old = drawing.about(), at = camera.now, all = app.whole(), was = app.running, kind = old.view;
      const told = (part) => { $("reel").firstChild.style.width = `${part * 100}%`; $("look-size").textContent = say("filming", { n: Math.round(part * 100) }); };
      const c = colours(), { home } = camera, heads = app.view.querySelector(".heads"), shape = value("shape");
      const area = { x: home.x - 1600, y: home.y - 1600, w: home.w + 3200, h: home.h + 3200 };
      const still = (one) => picture({ all: false, seen: area, stage: area, still: one });
      const snap = Object.assign((level, k) => (heads ? [still({ level, k, only: "rest" }), still({ level, k, only: "heads", down: true })] : [still({ level, k })]), { area, top: Number(heads?.dataset.top || 0) });
      $("saved").textContent = ""; told(0);
      app.running = false;
      try {
        const made = await Film.make({
          canvas: $("film-now"), shape, follow: $("film-follow").checked, home, kind, names: app.names, pace: look.pace, snap, look, c, big: suited.big,
          title: app.source.title || "", logo: Wear.logoOf(look), credit: Wear.credits(look, app.source), bar: look.bar === "ink", signal: stopper.signal, told, slowly,
          run: {
            name: drawing.run.name, question: app.source.question || "", seconds: [...drawing.seconds], last: drawing.last, size: 1.1 * suited.big, where: drawing.where,
            words: () => ({ rows: $("say").classList.contains("several") ? [...$("say").children].map((one) => ({ number: one.firstChild.textContent, say: one.lastChild.textContent.trim() })) : null, number: $("nth").textContent.split(" /")[0], say: $("say").textContent, real: $("real").textContent }),
            pose(i, state) { app.goal = null; drawing.pose(i, state); return app.goal?.(shape === "tall"); },
            done() { drawing.pose(old.index, null); if (old.chosen) drawing.choose(old.chosen, true); app.running = was; camera.go(at, true); if (all) camera.fit(true); },
          },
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
      $("film-inside").textContent = typeof how === "object" ? say("film_own", { go: count("go"), pass: count("pass"), none: count(null) }) : say({ ask: "film_ask", always: "film_go", pass: "film_pass" }[how]);
    }

    /* ---------- files ---------- */
    /** The data as people see it now: their times, their theme, and who sees it where. */
    function data() {
      const { look: first, looks, ...source } = app.asPlayed(app.data), id = state.theme, next = { ...source, audience: { who: state.who, where: state.where } };
      const given = id === "#first" ? first : looks?.[id], others = { ...looks };
      if (id !== "#first") { delete others[id]; if (first && Object.keys(first).length) others[others.first ? "first-1" : "first"] = first; }
      const kept = { icons: first?.icons, fonts: given?.fonts };
      next.look = app.edited[id] ? { ...app.edited[id], ...kept } : { ...given, icons: first?.icons };
      if (Object.keys(others).length) next.looks = others;
      return JSON.stringify(next, null, 2);
    }
    async function save(kind) {
      const about = app.drawing.about(), all = ["drawio", "mmd", "json", "look"].includes(kind);
      const name = [app.name, app.at.replaceAll("/", "-"), all || about.view === "map" ? "" : `${about.run}-${about.view}`].filter(Boolean).join("-"), file = `${name}.${{ look: "look.json", film: film?.ending }[kind] || kind}`;
      const text = {
        svg: picture, json: data, look: () => JSON.stringify(app.raw, null, 2),
        drawio: () => { const own = JSON.parse(app.extra("as-drawio")); return Saver.drawio(own.text, own.stand, colours(), app.look, app.source); },
        mmd: () => Saver.mermaid(JSON.parse(app.extra("as-mmd")), colours(), app.look, app.source),
      }[kind]?.();
      try {
        if (framed && all) {
          await navigator.clipboard.writeText(text);
          $("saved").textContent = say({ drawio: "copied_drawio", mmd: "copied_mmd" }[kind] || "copied_file");
          return;
        }
        Saver.give(kind === "film" ? film.blob : kind === "png" ? await Saver.png(picture()) : new Blob([text], { type: kind === "svg" ? "image/svg+xml" : "text/plain" }), file);
        $("saved").textContent = `${say("saved", { x: file })} ${framed ? say("maybe_not") : ""}`.trim();
      } catch { $("saved").textContent = say("save_failed"); }
    }

    /* ---------- the card ---------- */
    $("export").addEventListener("click", () => {
      app.drawing.halt(); reel(null);
      $("as-video").hidden = !app.drawing.run;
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
