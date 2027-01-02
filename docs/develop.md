# Develop

```sh
make            # every command
make lint       # format, mistakes, and the skill and plugin files (Ruff runs through uvx)
make test       # Python tests, and the page's own code in Node
make test.wide  # 200 made-up systems, before a change to placing, arrows or labels
make examples   # draw the pictures of the guide again
make package    # a ZIP of each edition, unpacked and tried in an empty place
```

## Where things are

| Folder | What it holds |
| --- | --- |
| `skills/sketchif/SKILL.md` | What the agent always reads. Keep it short |
| `skills/sketchif/references/` | What the agent reads only when it needs it |
| `skills/sketchif/scripts/engine/` | The model, the drawing and its checks |
| `skills/sketchif/scripts/formats/` | The page, and the files of other tools: out, and in again |
| `skills/sketchif/assets/` | The page's own code and style |
| `workshop/tests/` | Tests, with made-up systems in `support.py` |
| `workshop/tests/small/` | Three small drawings with nearly everything that a drawing can have. For drawings inside, see `kubernetes.json` |
| `workshop/tests/drawings/` | A shop, a bank and a library that moves, as big as real ones |
| `extras/` | The guides of the full edition. An installer puts the folder into the skill |
| `examples/` | Fifteen drawings of real things, as data. Eleven are maps of open-source projects, and the first page of the site shows ten of them. `gitlab-2017.json` retells an outage from the public report of a company. `kubernetes.json` shows drawings inside a drawing, and the tests use it. Nobody from the field has checked these three yet: `travel-approval.json` (a process with yes, no and a way back), `pen-trial.json` (how many people stay in a study) and `course-move.json` (a plan over two years) |
| `workshop/evals/` | Requests that should and shouldn't start the skill, and what a good answer does |
| `workshop/tools/` | `validate.py`, `side_by_side.py` runs the tests, `package.py`, `verify_package.py` |

## How a drawing is made

1. `arrange.py` tries a few starts. In each one, boxes and groups change places while that
   lowers the cost: crossings, long arrows, and a page that's too big.
2. `compose.py` draws the best ones with real arrows (`route.py`) and names (`label.py`), and
   keeps the calmest. `measure.py` says how calm a finished drawing is.
3. `check.py` measures the result again and trusts none of them.
4. `paint.py` draws it, with the shapes from `shapes.py` and the list from `legend.py`.

Around that, one file has one job:

| File in `engine/` | What it does |
| --- | --- |
| `model.py` | Reads the data and says what is wrong in it |
| `mirror.py` | Turns a finished picture for people who read from right to left, so that nothing else has to know about it |
| `views.py` | The views beside the map: how to draw each one, and where its data stands |
| `tree.py` | Places from the top to the bottom, for `"shape": "tree"`, and arrows that part below a box |
| `causes.py` | Causes of a fault: if the top happens, and which smallest groups of causes are enough |
| `questions.py` | Decisions: a part that `is` a question, and its answers |
| `counts.py` | How many are left at each step, why the others left, and who owns how much |
| `kinds.py` | Says it when a value is of the wrong kind, like a number where a list belongs |
| `more.py` | The tables and fields that a kind of drawing adds. `change`, `show`, `compare` and `check` know them from here |
| `rules.py`, `words.py` | Read `rules.js` and `words.js`: what the script and the page both have to know, and to say |
| `place.py`, `text.py`, `fit.py` | How big a box is, how wide words are, and smaller words for a wide font |
| `runs.py`, `nest.py` | Follow a run while a part is off, also through smaller drawings |
| `plan.py`, `paint_plan.py` | A plan over time: its dates, its longest chain, what moves when a task is late, and its picture |
| `change.py` | Changes a piece, and gives a piece |
| `join.py` | Puts what people changed on a page into the data, and finds what both sides changed |
| `found.py`, `bring.py` | What a file of another tool holds, and what of it becomes a change here |
| `sources.py`, `secrets.py` | Look facts up in their files, and stop at passwords |
| `icons.py`, `picture.py`, `files.py` | Icons from the project, which files are safe, and only from inside a folder |
| `pack.py` | Icon packs: may this one be used, its notice, and one icon of it as a plain shape |
| `flow.py`, `flow_place.py` | Lay some runs on top of each other as one process, and find its places and ways |
| `signs.py`, `flow_check.py` | Draw a process with the basic symbols of BPMN 2.0.2, and measure it again |

`steps.py` and `lanes.py` draw one run. They need no search, because every step has its own row.
`compare.py` finds the differences between two versions, and `redline.py` draws them.

`look.py` checks a look, `colour.py` measures it, `taste.py` warns, and `dress.py` puts it on a file. `rider.py` measures
if a running icon is even.
`choice.py` draws two or three looks side by side and mixes them, and `brand.py` finds what a project
already looks like. `fonts.py` carries open fonts.

A box with a saved place is never moved, so none of this happens in an update.

And in `formats/`:

| File | What it does |
| --- | --- |
| `data.py`, `page.py` | The data as text, and the page |
| `scene.py`, `doors.py` | What a finished map shows, as plain data without colours, and the tags of a smaller drawing |
| `worn.py` | A look on the boxes of a map, in real values and small pictures |
| `cells.py` | Every shape, word, picture and arrow of a finished map with its place, for a tool where people go on with it |
| `drawio.py`, `excalidraw.py`, `mermaid.py` | The files for these tools, from the ones above |
| `from_drawio.py`, `from_excalidraw.py` | Read a file of these tools, ours or not, and say what is in it. They decide nothing |

## How the page works

| File in `assets/` | What it does |
| --- | --- |
| `page.js`, `viewer.css` | The frame, and the style of everything. It joins the files below |
| `rules.js` | What the script and the page both have to know: allowed values, limits, and the words about them |
| `views.js` | What the page has to know about each view, so that no other file asks for its name |
| `viewer.js` | The drawing: facts, "what if this stops?", the run on the screen, and the times on the lines |
| `runs.js`, `motion.js` | What a run is, without a picture, and where its points move |
| `flow.js` | A process: the look on its symbols, and which of its runs stop |
| `nest.js`, `inside.js` | Smaller drawings: which part holds which one, and the way in and out |
| `around.js` | The small maps of the drawings around an inner one, and the way back to each |
| `plan.js` | The same as `plan.py` and `paint_plan.py`, because a look and a late task draw a plan again. And the panel of a row |
| `doors.js` | Where the tags stand that say where the big drawing comes in and goes out |
| `causes.js` | What the causes that people switch on lead to, and the numbers and shares of a part. The twin of `causes.py` |
| `camera.js` | Zoom, move, and fly to a part |
| `skin.js` | The colours of a look, its checks, and how it fits a place |
| `shapes.js`, `wear.js` | Draw every shape of a look, and put it on a finished drawing. No box ever moves |
| `card.js`, `timing.js`, `export.js` | The Theme card, the Timing menu and the Export card |
| `rider.js` | The running icon: is it even, where is its middle, and how does it look on the page and in a video |
| `paste.js` | An icon that somebody pastes: is it safe, is it a line icon, and how does it become a running icon? |
| `keep.js` | What people change on the page stays: in its file, in the browser, or in a copy. And what is new since the script drew it |
| `buttons.js` | The sign on each button |
| `controls.js`, `tips.js` | Selects, fields and tooltips, because the browser's own ones can't follow a look |
| `list.js` | Every part in one list beside the drawing: find one, go there, or switch it off |
| `others.js` | The files for other tools, letter by letter the same as from `formats/` |
| `save.js`, `film.js` | One closed SVG, a PNG, and a video of a run |
| `mirror.js` | Turns a finished drawing for people who read from right to left. The twin of `mirror.py` |
| `lines.js` | Breaks a text into lines, also in Chinese and Japanese. The twin of `text.py` |
| `words.js` | Every word that people read on a page or in a drawing, apart from the data. The script reads it too |
| `words-vi.js`, `words-de.js`, `words-ja.js`, `words-ar.js` | The same words in other languages. A page carries only its own |

The page works without Python, so some code is there twice: `skin.js` checks a look like `look.py` and
`taste.py`, `rider.js` measures like `rider.py`, and `shapes.js` draws the same shapes as `shapes.py` and `dress.py`.
What they know stands once, in `rules.js`. `skin.test.js`, `rider.test.js` and `shapes.test.js` ask both sides and compare
the answers letter by letter.

## The editor

**Edit** opens it on every page, and `"edit": false` leaves it out. Each of the first files below does the same as its twin
in `engine/`. `text.test.js`, `sheet.test.js`, `paint.test.js`, `guard.test.js` and `acts.test.js` ask both sides.

| File in `assets/` | What it does |
| --- | --- |
| `text.js` | How wide a text is, and where its lines break |
| `model.js`, `counts.js` | A drawing with all that it needs to be drawn, and the numbers on its boxes |
| `place.js` | How big a box is, and the border of a group |
| `tree.js` | Places and arrows from the top to the bottom. The twin of `tree.py` |
| `route.js`, `label.js` | The arrows between boxes, and where their words stand |
| `sheet.js` | All of that together. And what lies on what, and where the nearest free place is |
| `paint.js`, `steps.js`, `lanes.js` | The map, and a run as a list and in lanes, letter by letter the same as from the script |
| `weave.js`, `process.js` | A process: what `flow.py` and `flow_place.py` say, and its picture |
| `scene.js` | What a map shows, for `others.js`. The script puts the same into a page |
| `change.js` | A small change to the data, like `S change` makes it, and the change between two states |
| `gaps.js` | What the script refuses in a tree after an edit: numbers that don't add up, a question without answers |
| `guard.js` | Secrets that somebody types, found before they are in the drawing |
| `acts.js` | Everything that people do: add, move, group, copy, put inside, and so on. In goes the data, and out comes a change |
| `redraw.js` | All views of a level from new data, the same as the script puts into a page |
| `edit.js`, `edit.css` | The screen of the editor: the canvas, the bars, back and again, and the way in and out |
| `hands.js` | Mouse, finger and pen: pick, pull, move the paper, and the handles around a box |
| `keys.js` | Every action once: its key, when it works, and what it does. The menu and the list of all actions |
| `editcard.js` | The card of what is picked |
| `rail.js` | A run as one line, to add and change its steps |
| `credits.js` | Whose icons, logos and fonts a drawing has, with their notices |

Every change goes through `acts.js`, and nothing else touches the data. The screen draws the real map again after each one, so
what people see in the editor is what the page shows later.

## A few rules

- The skill uses only Python's standard library and plain JavaScript.
- Everything that the skill needs lies in its own folder. Tests and tools stay outside, so nobody
  installs them.
- No command has the name of the skill, because the skill is already one: `/sketchif`.
- A rule stands in one file, and other files name that file. `test_words.py` checks that every command, option,
  section and field in a text is really there.
- Every guide is on a way that begins at `SKILL.md`. `make lint` finds the ones that aren't.

## A new kind of drawing

Each kind has its own files, and one line in each of these places:

1. `more.py`: its table beside `runs`, or its field of a part or a link. `change`, `show`, `compare` and `check` then
   know it.
2. `views.py`: how to draw it, when it's a view of its own. `export --view` and the page then have it.
3. `views.js`: what the page has to know about it. Its own code calls `Views.add`, and its file goes into `SCRIPTS` in
   `page.py`.
4. `words.js` and `buttons.js`: its words, its name as `view_...`, and its sign.
5. `data.md`: one row that names its guide in `references/`.

## Core and extras

- **Core** is `skills/sketchif/`. It has every feature and works alone. npx, the Claude Code plugin and
  `sketchif.zip` give this one.
- **Full** is core with `extras/` inside. The installers give it, and so does `sketchif-full.zip`.
- Extras are know-how for the agent, and no code. So every page works the same in both.
- Core knows only `extras/index.md`, in one place of `SKILL.md`. A rule that both need stands in core.
- A new extra needs a row in `extras/index.md` that says when the agent reads it. Try it with a real project first,
  with nothing but the commands of core. No lists of products: they get old.

## A new version

1. Change the number in `workshop/pyproject.toml`, in both files of `.claude-plugin/`, and
   in the badge of `README.md`.
2. Write what's new on top of `CHANGELOG.md`.
3. Run `make lint test package`. It stops when the numbers don't agree.
4. Commit, and tag it, like `v0.2.0`. GitHub then packs both ZIPs and publishes them as a release.
