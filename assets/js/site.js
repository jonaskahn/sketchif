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
  if (!$("viewer")) return;

  /** A live page of sketchif in a frame. `ready` gets its window. */
  function live(address, title, ready) {
    const frame = document.createElement("iframe");
    frame.title = title;
    frame.src = address;
    frame.addEventListener("load", () => { try { ready?.(frame.contentWindow); frame.focus(); } catch { /* opened as a file: the page still works */ } });
    return frame;
  }

  /* the first drawing: ten looks, and it runs */
  const hero = document.querySelector(".hero"), pic = $("hero-pic"), stage = $("stage"), run = $("run"), stop = $("stop");
  let frame = null, now = "ember";
  const dress = (window) => {
    const ids = { ember: "look" }, button = window.document.querySelector(`#themes [data-theme="${ids[now] || now}"]`) || window.document.querySelector("#themes [data-theme]");
    button?.click();
  };
  all("[name=look]").forEach((input) => input.addEventListener("change", () => {
    now = input.value;
    hero.style.setProperty("--page", input.dataset.page);
    hero.style.setProperty("--ink", input.dataset.ink);
    hero.style.setProperty("--quiet", input.dataset.quiet);
    pic.src = `assets/img/hero/${now}.webp`;
    if (frame) try { dress(frame.contentWindow); } catch { /* the frame has its own Theme button */ }
  }));
  run.addEventListener("click", () => {
    frame = live("live/how-it-works.html", "How sketchif works, live", dress);
    stage.append(frame); stage.classList.add("on"); run.hidden = true; stop.hidden = false;
  });
  stop.addEventListener("click", () => { frame.remove(); frame = null; stage.classList.remove("on"); run.hidden = false; stop.hidden = true; run.focus(); });

  /* the strips */
  for (const strip of all(".strip")) {
    const list = strip.querySelector("ul"), [back, on] = all(".go", strip);
    const edge = () => { back.disabled = list.scrollLeft < 8; on.disabled = list.scrollLeft + list.clientWidth > list.scrollWidth - 8; };
    const move = (way) => list.scrollBy({ left: way * list.clientWidth * 0.8, behavior: calm.matches ? "auto" : "smooth" });
    back.addEventListener("click", () => move(-1));
    on.addEventListener("click", () => move(1));
    list.addEventListener("scroll", edge, { passive: true });
    new ResizeObserver(edge).observe(list);
  }

  /* one drawing, big */
  const box = $("viewer"), shots = all(".shot"), views = { steps: "steps", lanes: "lanes" };
  const big = $("v-pic");  // it leaves the page while a live drawing stands there
  let at = 0;
  const show = (n) => {
    at = (n + shots.length) % shots.length;
    const { name, title, say, look, live: page, from } = shots[at].dataset, small = shots[at].querySelector("img");
    $("v-title").textContent = title;
    $("v-say").textContent = [say, `Look: ${look}`].filter(Boolean).join(" · ");
    big.src = `assets/img/demo/${name}.webp`; big.alt = small.alt; big.width = small.width; big.height = small.height;
    $("v-stage").style.background = shots[at].style.background;
    $("v-stage").replaceChildren(big);
    $("v-run").hidden = !page; $("v-run").dataset.on = ""; $("v-run").querySelector("span").textContent = "Run it";
    $("v-open").href = `assets/img/demo/${name}.webp`; $("v-open").textContent = "Full size";
    $("v-from").replaceChildren("Facts from ", ...from.split(" ").flatMap((address, i) => {
      const link = document.createElement("a");
      const { hostname, pathname } = new URL(address), way = pathname.split("/").filter(Boolean);
      link.href = address; link.textContent = hostname === "raw.githubusercontent.com" ? `${way[1]}: ${way.at(-1)}` : hostname.replace("www.", "");
      return i ? [", ", link] : [link];
    }));
  };
  shots.forEach((shot, n) => shot.addEventListener("click", () => { show(n); box.showModal(); }));
  $("v-back").addEventListener("click", () => show(at - 1));
  $("v-on").addEventListener("click", () => show(at + 1));
  $("v-close").addEventListener("click", () => box.close());
  box.addEventListener("click", (event) => { if (event.target === box) box.close(); });
  box.addEventListener("close", () => { $("v-stage").replaceChildren(); shots[at].focus(); });
  box.addEventListener("keydown", (event) => { if (event.key === "ArrowLeft") show(at - 1); if (event.key === "ArrowRight") show(at + 1); });
  $("v-run").addEventListener("click", () => {
    const { live: page, title, kind } = shots[at].dataset, button = $("v-run");
    if (button.dataset.on) return show(at);
    button.dataset.on = "1"; button.querySelector("span").textContent = "Picture";
    $("v-open").href = page; $("v-open").textContent = "Own page";
    $("v-stage").replaceChildren(live(page, `${title}, live`, (window) => window.sketchif?.drawing?.see?.(views[kind] || "map")));
  });
})();
