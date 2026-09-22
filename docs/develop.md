# Develop

```sh
make            # every command
make lint       # format, mistakes, and the skill and plugin files (Ruff runs through uvx)
make test       # Python tests, and the page's own code in Node
make test.wide  # 200 made-up systems, before a change to placing, arrows or labels
make examples   # draw the examples again after a change to the page
make package    # one ZIP, unpacked and tried in an empty place
```

## Where things are

| Folder | What it holds |
| --- | --- |
| `skills/sketchif/SKILL.md` | What the agent always reads. Keep it short |
| `skills/sketchif/references/` | What the agent reads only when it needs it |
| `skills/sketchif/scripts/engine/` | The model, places, arrows, labels, runs and checks |
| `skills/sketchif/scripts/formats/` | The page, draw.io and Mermaid |
| `skills/sketchif/assets/` | The page's own code and style |
| `workshop/tests/` | Tests, with made-up systems in `support.py` |
| `workshop/evals/` | Requests that should and shouldn't start the skill, and what a good answer does |
| `workshop/tools/` | `validate.py`, `package.py`, `verify_package.py` |

## A few rules

- The skill uses only Python's standard library and plain JavaScript.
- Everything that the skill needs lies in its own folder. Tests and tools stay outside, so nobody
  installs them.
- No command has the name of the skill, because the skill is already one: `/sketchif`.
- Every guide is named in `SKILL.md`. `make lint` finds the ones that aren't.

## A new version

1. Change the number in `workshop/pyproject.toml` and in both files of `.claude-plugin/`.
2. Write what's new on top of `CHANGELOG.md`.
3. Run `make lint test package`. It stops when the numbers don't agree.
4. Commit, and tag it, like `v0.2.0`.
