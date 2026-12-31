<div align="center">
  <img src="docs/logo.svg" alt="" width="128" />

# sketchif

**A drawing that you can run.**

An agent skill that draws how a system works. Your team can press each part, run it, and switch a part off.

[![version](https://img.shields.io/badge/version-1.0.0-2563FF?style=flat-square)](.claude-plugin/plugin.json)
[![format](https://img.shields.io/badge/format-agent_skill-2563FF?style=flat-square)](https://agentskills.io)
[![license](https://img.shields.io/badge/license-GPL--3.0-2563FF?style=flat-square)](LICENSE)

</div>

<p align="center">
  <a href="https://jonaskahn.github.io/sketchif/"><img src="docs/gallery/strip.webp" width="100%" alt="Four drawings beside each other: Pi-hole on dark green, Jitsi Meet on pale blue, Matrix on pale green, and Flamenco on warm brown. Each one has a single strong colour for its main run." /></a>
  <br><sub>Ten questions about real open-source projects, and each answer runs. <a href="https://jonaskahn.github.io/sketchif/">Try them in your browser</a></sub>
</p>

## When to use it

| When | Say | You get |
|---|---|---|
| You want to see the whole system | “draw what docker-compose.yml describes” | A **map**, with the source of every fact |
| You want to follow one thing | “show what happens when a customer orders” | The run in **steps**, with real times |
| You want to know who does what | “who does what until a patch is released?” | **Lanes**, one for each person or team |
| A process has more than one way | “how does a travel request get approved?” | The **process**: lanes, questions, and ways back |
| Work takes weeks or months | “what happens if the ethics approval is late?” | A **plan** with dates, and what moves |
| Something can go wrong | “what can cause this, and what is enough for it?” | A **tree** of causes |
| Two versions are different | “what is different from last month?” | **What changed**, both versions in one picture |
| Something could break | “what if the card company is down?” | What still works, what stops, and where |
| A drawing is old | “is this drawing still right?” | Every fact, looked up in its source |

You get one HTML page that works offline. Where nobody knows an answer, the page says "not known". It never guesses.

## You choose the look

There is no default look and no list of themes. The agent asks how many you want (three by default), and makes calm looks from the things of your business: the colours, the font, the sign and the running icon. It recommends one. You answer in your own words, like “2” or “our blue, #1F55D6”. [More about looks](docs/guide.md#choose-how-it-looks)

<p align="center">
  <img src="docs/diagrams/looks.svg" alt="Three calm looks of one drawing: pale blue glass with a blue way, a dark evening with a green one, and planner paper with a raspberry one. The first one is recommended." width="820" />
</p>

## How to use it

**1. Install.** It needs Python 3.10 or newer, and no packages.

| | Core | Full |
|---|---|---|
| **Has** | Everything that this page shows | Core, plus `extras/`: guides that make the agent better at one kind of drawing, like an approval, an incident or an AI agent |
| **You get it with** | npx, the Claude Code plugin, an upload | The installer |

Full, on macOS and Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.sh | sh
```

Full, on Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.ps1 | iex
```

Core, for any agent that reads [Agent Skills](https://agentskills.io):

```sh
npx skills add jonaskahn/sketchif -g
```

**Claude Code plugin (core)**

In Claude Code, add the marketplace, then install the plugin and its skill:

```text
/plugin marketplace add jonaskahn/sketchif
/plugin install sketchif@sketchif
```

Use `/sketchif` followed by what you want to draw.

[All ways to install, the plugin, uploads, and how to remove it](docs/install.md)

**2. Ask in your own words.**

```text
draw how our shop takes an order, and let me choose the look
```

**3. Open the page.** Press a part for its facts. Press **Run** to follow what happens. Press **What if this stops?** to switch a part off. **Edit** changes the drawing itself, with a mouse, a finger or a pen. **Theme** changes the look, and **Export** gives PNG, SVG, a video, draw.io, Excalidraw or Mermaid.

To try it without an agent, open [a live drawing](https://jonaskahn.github.io/sketchif/live/jitsi.html).

## What you keep

```text
shop.html             # the page: it holds its own data, so you can change it later
looks/chosen.json     # the look that this project chose
icons/icons.json      # which logo and icon pack came from where, and what its owner allows
```

## More

- **See it:** [twenty live drawings](https://jonaskahn.github.io/sketchif/showcase.html) · [the data of fifteen examples](examples)
- **Learn it:** [the guide](docs/guide.md) · [choose a look](https://jonaskahn.github.io/sketchif/docs/looks.html) · [the idea](docs/idea.md)
- **Work on it:** [develop](docs/develop.md) · [milestones](docs/milestones.md) · [changelog](CHANGELOG.md)

[GPL-3.0-only](LICENSE), also for the viewer inside each page. Your own data and words stay yours.
The line icons in the examples are from [Lucide](https://lucide.dev), and [its notice](examples/LUCIDE-LICENSE.txt) goes with them.
