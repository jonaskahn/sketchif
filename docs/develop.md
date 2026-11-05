# Develop

```sh
make            # every command
make lint       # format, mistakes, and the skill and plugin files (Ruff runs through uvx)
make test       # Python tests, and the page's own code in Node
make test.wide  # 200 made-up systems, before a change to placing, arrows or labels
make examples   # draw the pictures of the guide again
make package    # one ZIP, unpacked and tried in an empty place
```

## Where things are

| Folder | What it holds |
| --- | --- |
| `skills/sketchif/SKILL.md` | What the agent always reads. Keep it short |
| `skills/sketchif/references/` | What the agent reads only when it needs it |
| `skills/sketchif/scripts/engine/` | The model, the drawing and its checks |
| `skills/sketchif/scripts/formats/` | The page, draw.io and Mermaid |
| `skills/sketchif/assets/` | The page's own code and style |
| `workshop/tests/` | Tests, with made-up systems in `support.py` |
| `workshop/tests/small/` | Three small drawings with everything that a drawing can have |
| `workshop/tests/drawings/` | A shop and a bank, as big as real ones |
| `examples/` | Ten real open-source projects, as data. Their pages are on the site. `kubernetes.json` shows drawings inside a drawing, and the tests use it |
| `workshop/evals/` | Requests that should and shouldn't start the skill, and what a good answer does |
| `workshop/tools/` | `validate.py`, `package.py`, `verify_package.py` |

## How a drawing is made

1. `arrange.py` tries a few starts. In each one, boxes and groups change places while that
   lowers the cost: crossings, long arrows, and a page that's too big.
2. `compose.py` draws the best ones with real arrows (`route.py`) and names (`label.py`), and
   keeps the calmest. `measure.py` says how calm a finished drawing is.
3. `check.py` measures the result again and trusts none of them.
4. `paint.py` draws it, with the shapes from `shapes.py` and the list from `legend.py`.

`steps.py` and `lanes.py` draw one run. They need no search, because every step has its own row.
`compare.py` finds the differences between two versions, and `redline.py` draws them.

`look.py` checks a look, `colour.py` measures it, `taste.py` warns, and `dress.py` puts it on a file.
`choice.py` draws two or three looks side by side and mixes them, and `brand.py` finds what a project
already looks like. `fonts.py` carries open fonts.

A box with a saved place is never moved, so none of this happens in an update.

## How the page works

| File in `assets/` | What it does |
| --- | --- |
| `viewer.js` | The drawing: facts, runs, "what if this stops?", and the times on the lines |
| `page.js` | The frame around it. It joins everything below |
| `camera.js` | Zoom, move, and fly to a part |
| `skin.js` | The colours of a look, its checks, and how it fits a place |
| `shapes.js`, `wear.js` | Draw every shape of a look, and put it on a finished drawing. No box ever moves |
| `card.js`, `timing.js`, `export.js` | The Theme card, the Timing menu and the Export card |
| `controls.js`, `tips.js` | Selects, fields and tooltips, because the browser's own ones can't follow a look |
| `save.js`, `film.js` | One closed SVG, a PNG, and a video of a run |
| `words.js` | The words that change while people use the page |

`skin.js` and `look.py` know the same rules, and `shapes.js` draws the same shapes as `shapes.py` and
`dress.py`. `skin.test.js` and `shapes.test.js` ask both sides and compare the answers letter by letter.

## A few rules

- The skill uses only Python's standard library and plain JavaScript.
- Everything that the skill needs lies in its own folder. Tests and tools stay outside, so nobody
  installs them.
- No command has the name of the skill, because the skill is already one: `/sketchif`.
- Every guide is named in `SKILL.md`. `make lint` finds the ones that aren't.

## A new version

1. Change the number in `workshop/pyproject.toml` in both files of `.claude-plugin/`, and
   in the badge of `README.md`.
2. Write what's new on top of `CHANGELOG.md`.
3. Run `make lint test package`. It stops when the numbers don't agree.
4. Commit, and tag it, like `v0.2.0`. GitHub then packs the ZIP and publishes it as a release.
