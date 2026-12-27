/* SPDX-License-Identifier: GPL-3.0-only */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id), all = (what, where = document) => [...where.querySelectorAll(what)];
  const calm = matchMedia("(prefers-reduced-motion: reduce)");

  /* light or dark */
  const theme = document.querySelector(".theme-btn"), root = document.documentElement;
  const press = () => theme.setAttribute("aria-pressed", root.dataset.theme === "dark");
  press();
  theme.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("sketchif-theme", root.dataset.theme); } catch { /* only for this visit */ }
    press();
  });

  /* the menu on a phone */
  const menu = document.querySelector(".menu-btn"), nav = $("site-nav");
  const open = (yes) => { menu.setAttribute("aria-expanded", yes); nav.classList.toggle("open", yes); };
  menu.addEventListener("click", () => open(menu.getAttribute("aria-expanded") !== "true"));
  nav.addEventListener("click", (event) => { if (event.target.closest("a")) open(false); });
  addEventListener("keydown", (event) => { if (event.key === "Escape" && nav.classList.contains("open")) { open(false); menu.focus(); } });

  /* copy */
  for (const button of all(".copy")) button.addEventListener("click", async () => {
    const words = button.previousElementSibling.textContent;
    try { await navigator.clipboard.writeText(words); button.textContent = "Copied"; } catch {
      getSelection().selectAllChildren(button.previousElementSibling); button.textContent = "Press Ctrl+C";
    }
    setTimeout(() => { button.textContent = "Copy"; }, 1800);
  });

  /* tabs */
  for (const list of all("[role=tablist]")) {
    const tabs = all("[role=tab]", list);
    const choose = (tab) => {
      for (const one of tabs) { const on = one === tab; one.setAttribute("aria-selected", on); one.tabIndex = on ? 0 : -1; $(one.getAttribute("aria-controls")).hidden = !on; }
    };
    list.addEventListener("click", (event) => { const tab = event.target.closest("[role=tab]"); if (tab) choose(tab); });
    list.addEventListener("keydown", (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (!step) return;
      const next = tabs[(tabs.indexOf(document.activeElement) + step + tabs.length) % tabs.length];
      choose(next); next.focus(); event.preventDefault();
    });
    if (/Win/.test(navigator.platform) && $("t-win")) choose($("t-win"));
  }

  /* the showcase: the style sheet hides the cards, so it works without this too. Here the numbers and the address follow. */
  const sift = document.querySelector(".sift");
  if (sift) {
    const about = new URLSearchParams(location.search), cards = all(".card[data-size]"), asks = ["size", "levels"];
    const fits = (card, name, value) => value === "all" || card.dataset[name] === value;
    const count = () => {
      const now = Object.fromEntries(asks.map((name) => [name, sift.elements[name].value]));
      for (const name of asks) for (const one of sift.elements[name]) {
        const other = asks.find((n) => n !== name);
        one.nextElementSibling.querySelector("i").textContent = cards.filter((card) => fits(card, name, one.value) && fits(card, other, now[other])).length;
      }
      const left = cards.filter((card) => asks.every((name) => fits(card, name, now[name]))).length;
      const found = document.querySelector(".found");
      found.hidden = false; found.innerHTML = `<b>${left}</b> ${left === 1 ? "drawing" : "drawings"}`;
      const ask = new URLSearchParams(asks.filter((name) => now[name] !== "all").map((name) => [name, now[name]])).toString();
      history.replaceState(null, "", location.pathname + (ask && `?${ask}`) + location.hash);
    };
    for (const name of asks) { const wish = [...sift.elements[name]].find((one) => one.value === about.get(name)); if (wish) wish.checked = true; }
    sift.addEventListener("change", count);
    sift.addEventListener("submit", (event) => event.preventDefault());
    count();
  }

  /* the board on the first page: run it, and switch a part off */
  const demo = document.querySelector(".demo");
  if (demo) {
    const node = (name) => demo.querySelector(`[data-node="${name}"]`), wire = (n) => demo.querySelector(`[data-wire="${n}"]`);
    const token = demo.querySelector(".token"), told = demo.querySelector(".say-now"), play = demo.querySelector(".play");
    const steps = [
      { from: "you", to: "agent", needs: "agent", words: "1. You ask how something works, in your own words." },
      { from: "agent", to: "script", needs: "agent", words: "2. The agent reads your files and writes small data, with a source for each fact." },
      { from: "script", to: "page", needs: "script", words: "3. The script places the boxes, checks the result and writes one page." },
      { from: "page", to: "team", needs: "page", words: "4. Your team opens the page, presses the parts and runs them." },
    ];
    const down = { agent: false, script: false };
    let turn = 0;
    const clear = () => { for (const one of demo.querySelectorAll(".lit")) one.classList.remove("lit"); token.classList.remove("on"); };
    const walk = (path, mine) => new Promise((done) => {
      if (calm.matches || !path.getTotalLength) { done(); return; }
      const long = path.getTotalLength(); let start = 0;
      const move = (time) => {
        if (mine !== turn) { done(); return; }
        start ||= time;
        const part = Math.min(1, (time - start) / 700), at = path.getPointAtLength(long * part);
        token.setAttribute("cx", at.x); token.setAttribute("cy", at.y); token.classList.add("on");
        if (part < 1) requestAnimationFrame(move); else done();
      };
      requestAnimationFrame(move);
    });
    const run = async () => {
      const mine = ++turn; clear();
      for (let i = 0; i < steps.length; i++) {
        const step = steps[i];
        if (down[step.needs]) {
          told.textContent = `It stops at step ${i + 1}: the ${step.needs} is off, so no new page is drawn. A page you already have still opens.`;
          token.classList.remove("on"); return;
        }
        node(step.from).classList.add("lit"); wire(i + 1).classList.add("lit"); told.textContent = step.words;
        await walk(wire(i + 1), mine);
        await new Promise((next) => setTimeout(next, calm.matches ? 0 : 900));
        if (mine !== turn) return;
        node(step.to).classList.add("lit");
      }
      token.classList.remove("on");
      if (calm.matches) told.textContent = "All four steps work: your question became a page that your team can use.";
    };
    play.addEventListener("click", run);
    for (const name of ["agent", "script"]) {
      const button = demo.querySelector(`.off-${name}`);
      button.addEventListener("click", () => {
        down[name] = !down[name]; turn++; clear();
        button.setAttribute("aria-pressed", down[name]); node(name).classList.toggle("down", down[name]);
        const off = Object.keys(down).filter((key) => down[key]);
        told.textContent = off.length ? `The ${off.join(" and the ")} ${off.length > 1 ? "are" : "is"} off. No new page can be drawn, but a page you already have still opens. Press Run to see where it stops.` : "Everything is on again.";
      });
    }
    demo.querySelector(".demo-acts").hidden = false;
  }

  /* ten drawings on one stage, and each one runs in it */
  const halt = () => {
    const now = document.querySelector(".show-one.running");
    if (now) { now.querySelector("iframe").remove(); now.classList.remove("running"); }
  };
  const picks = all(".picks a");
  if (picks.length) {
    const choose = (id) => {
      const one = picks.find((pick) => pick.hash === `#${id}`) || picks[0];
      halt();
      for (const pick of picks) {
        const on = pick === one;
        if (on) pick.setAttribute("aria-current", "true"); else pick.removeAttribute("aria-current");
        $(pick.hash.slice(1)).classList.toggle("on", on);
      }
    };
    root.classList.add("js");
    for (const pick of picks) pick.addEventListener("click", (event) => {
      event.preventDefault(); choose(pick.hash.slice(1)); history.replaceState(null, "", pick.hash);
    });
    choose(location.hash.slice(1));
    addEventListener("hashchange", () => { if (picks.some((pick) => pick.hash === location.hash)) choose(location.hash.slice(1)); });
  }
  for (const run of all(".run")) run.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;  // a new tab opens the page itself
    event.preventDefault();
    const one = run.closest(".show-one"), on = one.classList.contains("running");
    halt();
    if (on) return;
    const page = document.createElement("iframe");
    page.title = `${run.dataset.title}, live`; page.src = run.href;
    page.addEventListener("load", () => {
      try { page.focus({ preventScroll: true }); if (!calm.matches) page.contentWindow.sketchif.drawing.play(); } catch { /* people press Run in the page */ }
    });
    one.querySelector(".screen").append(page); one.classList.add("running");
  });

  const view = $("view");
  if (view) {
  /* one drawing, three ways to read it */
  const views = all(".views button"), words = { map: "A map of how", steps: "Step by step, how", lanes: "Who does what when" };
  views.forEach((button, i) => button.addEventListener("click", () => {
    const [w, h] = view.dataset.sizes.split(" ")[i].split("x");
    view.src = `assets/img/ways/${button.dataset.view}.webp`; view.width = w; view.height = h;
    view.alt = `${words[button.dataset.view]} a Wikipedia edit reaches every reader`;
    view.parentElement.scrollTop = 0;
    for (const one of views) one.setAttribute("aria-pressed", one === button);
  }));
  }
})();
