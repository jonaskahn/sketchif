<p align="center">
  <img src="docs/logo.svg" alt="" width="128" />
</p>
<h1 align="center">sketchif</h1>
<p align="center">
  <strong>A drawing that you can run.</strong><br />
  Press a part for its facts, follow what the system does, and switch a part off to see what still works.
</p>

<p align="center">
  <img src="docs/diagrams/shop.svg" alt="An online shop: the customer app and the support site talk to the shop API, which saves orders, asks the card company, and leaves emails in a queue." width="820" />
</p>

## Why

Most drawings of systems are pictures. You look at them, nod, and nobody can say if the system really
works that way. sketchif makes a small model instead. The name is **sketch** plus **what if**.

It's a skill for your AI agent. You ask in your own words, the agent writes a small data file, and a
script draws the page and checks it. Where nobody knows an answer, the page says "not known". It never
guesses.

## Install

```sh
# macOS and Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.ps1 | iex
```

```sh
# Skills CLI (Node)
npx skills add jonaskahn/sketchif -g
```

It needs Python 3.10 or newer, and no packages. Plugins, uploads and one-project installs are in
[installation options](docs/install.md).

## Use cases

The lines below are examples. Your own words work too.

### See what connects to what

```text
draw what docker-compose.yml describes
```

You get one HTML file. It works offline, by day and by night, with a mouse, a finger or a keyboard. Press
a box or an arrow for its facts, and see where each fact comes from. Double-click a box to go close.

### Ask what still works

```text
what if the card company is down?
```

The page says which runs still work, which ones stop and where. A gap in the answer is a question for the
owner of that part.

### Ask if it's right

```text
is this drawing still right?
```

Every fact names its source, like `README.md:12`. The script looks there and says which words it can't
find. Passwords and keys never get into a drawing: the script stops when it sees one.

### Follow it step by step

```text
show what happens when a customer orders, in 20 seconds
```

Each step shows how long it really takes, from milliseconds to months. Slow steps stay longer on the
screen. The first run is also on the map itself, in red with step numbers.

The buttons on top switch the view: **Map**, **Steps** and **Lanes**. Steps show who talks to whom.
Lanes show who does what.

<p align="center">
  <img src="docs/diagrams/shop-steps.svg" alt="A customer orders, in five steps: each row has the sentence, the real time, the arrow between two parts, and what happens without the part that it reaches." width="820" />
</p>

Press **Timing** to see every time on its line, and change it there.

### Give it a theme

```text
make a theme for a flower market, people see it on a big screen at 4 in the morning
```

The agent takes the theme from real things of that business. The script checks the contrast, also for
colour-blind people, and fits the colours to the place: a projector, a phone in the sun, a printer.
Readers can change it with the **Theme** button. A theme can carry an open font inside the page. An
example is [a new teammate](examples/new-teammate.html), made from sticky notes and a door key.

### Show it to others

**Present** runs it on the full screen. **Export** gives a picture or a video of the run, wide, square
or tall, in the theme that you see. All of it happens in the browser, and nothing is sent anywhere.

### Change a small thing

```text
add a cache between the API and the database
```

Only the piece that changes is written. Every old box keeps its place.

### See what changed

```text
what is different from last month's drawing, and what breaks now that didn't before?
```

Both versions are on one picture. New, gone and changed parts are red. Under it you read things like
"Without Orders DB, a customer orders: it stops at step 6. Before: it goes on, but changes."

### Use it somewhere else

```text
give me this for draw.io, and a narrow picture for my phone
```

SVG, PNG, video, draw.io, Mermaid and JSON come from the same data.

### See the products that you use

```text
draw our Spring Boot services, with icons
```

The agent looks each icon up and keeps its source in `icons/icons.json`. Some owners limit their logo.
Then it asks you once for the project, or draws letters like "Sb".

### Try it without an agent

Open [examples/shop.html](examples/shop.html) in a browser. Press **Card company**, then
**What if this stops?** Or use the script:

```sh
python3 skills/sketchif/scripts/sketchif.py make examples/shop.json -o shop.html
python3 skills/sketchif/scripts/sketchif.py without shop.html pay
```

## The repository

```text
skills/sketchif/   the skill: SKILL.md, references, scripts, assets
workshop/          tests, evals and tools; nobody installs these
examples/          two drawings and their data
docs/              the idea, the milestones, installing, developing
.claude-plugin/    the plugin and its marketplace
```

## Read more

- [The idea](docs/idea.md)
- [Milestones, with every industry](docs/milestones.md)
- [Installation options](docs/install.md)
- [Develop](docs/develop.md)
- [Changelog](CHANGELOG.md)

## Licence

GPL-3.0-only. See [LICENSE](LICENSE). Each page that you make contains the viewer, and the viewer is
under this licence too. Your own data and words stay yours.
