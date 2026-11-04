#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The one command of sketchif. It needs Python 3.10 or newer and nothing else.

  sketchif.py make DATA.json [-o PAGE.html]     draw the page from the data
  sketchif.py brand FOLDER                      find the project's logos, icons, colours and fonts
  sketchif.py looks FILE [-o LOOKS.svg]         draw `look` and `looks` side by side, to choose from
  sketchif.py choose FILE 1 [--colours 2] [--icons 3]
                                                take a look, or mix them, and remember it
  sketchif.py show FILE [ID]                    print the data, or only one part, link or run
  sketchif.py change FILE 'JSON' [--dry]        change a piece, draw again, say what changed
  sketchif.py without FILE ID [ID ...]          say which runs still work without these parts
  sketchif.py check FILE [--sources FOLDER]     check the drawing, list what isn't known, and
                                                look the facts up in the files of that folder
  sketchif.py compare OLD NEW [-o OUT.svg]      say what is new, gone or changed, and which
                                                missing part stops more now
  sketchif.py export FILE svg|drawio|mermaid|json [-o OUT] [--tall] [--view steps|lanes [--run ID]]

FILE is a page or a data file. A page holds its own data.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from engine.brand import brand
from engine.change import change, piece
from engine.check import notes, problems
from engine.choice import KEPT, board, mixed, options, remembered, to_keep
from engine.compare import compare, say, stops, unsaid
from engine.compose import compose
from engine.fonts import bring_fonts
from engine.icons import bring_icons
from engine.lanes import paint_lanes
from engine.look import OWN, full_look, look_problems, looks_problems
from engine.model import DrawingError, build, parse
from engine.nest import (
    bring_inner,
    levels,
    name_of,
    nest_notes,
    places,
    standing_alone,
    trail,
    under,
    walk_nested,
    where,
    why,
)
from engine.paint import paint
from engine.place import SIZES
from engine.redline import redline, together
from engine.runs import main_run
from engine.secrets import secrets
from engine.sources import look_up, report, seen
from engine.steps import paint_steps
from engine.taste import like_another, look_notes, too_close
from formats.data import to_text
from formats.drawio import to_drawio
from formats.mermaid import to_mermaid
from formats.page import data_of, to_page

VIEWS = {"steps": paint_steps, "lanes": paint_lanes}
NAMES = (
    "make",
    "brand",
    "looks",
    "choose",
    "show",
    "change",
    "without",
    "check",
    "compare",
    "export",
)
ENDINGS = {"svg": "svg", "drawio": "drawio", "mermaid": "mmd", "json": "json"}


def main(words=None):
    """Run one command. The answer is 0 when all is well and 1 when something must be fixed."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in NAMES:
        one = commands.add_parser(name)
        one.add_argument("file", type=Path)
        if name in ("make", "looks", "compare", "export"):
            one.add_argument("-o", "--out", type=Path)
    commands.choices["choose"].add_argument("number", type=int, help="the number in the picture")
    for name in ("colours", "icons"):
        commands.choices["choose"].add_argument(f"--{name}", type=int, metavar="NUMBER")
    commands.choices["show"].add_argument("id", nargs="?")
    commands.choices["change"].add_argument("patch")
    commands.choices["change"].add_argument(
        "--dry", action="store_true", help="only say what would change"
    )
    commands.choices["check"].add_argument(
        "--sources", type=Path, metavar="FOLDER", help="look every fact up in the files here"
    )
    commands.choices["without"].add_argument("ids", nargs="+")
    commands.choices["export"].add_argument(
        "--view", choices=VIEWS, help="draw one run instead of the map (only svg)"
    )
    commands.choices["export"].add_argument("--run", help="which run, and not the first one")
    commands.choices["compare"].add_argument("new", type=Path)
    commands.choices["export"].add_argument("format", choices=ENDINGS)
    for name in ("compare", "export"):
        commands.choices[name].add_argument(
            "--inside", metavar="PLACE", help='a smaller drawing, like "sched/filter"'
        )
        commands.choices[name].add_argument(
            "--tall", action="store_true", help="arrange it again, for a phone or a document"
        )
    asked = parser.parse_args(words)
    try:
        return globals()[f"_{asked.command}"](asked) or 0
    except DrawingError as error:
        return _fail(error.problems)
    except (OSError, UnicodeDecodeError) as error:
        return _fail([f"Can't use this file: {error}"])


def _make(asked):
    out = asked.out or asked.file.with_suffix(".html")
    drawing = _open(asked.file, new=True)
    wrong = _draw(drawing, out)
    if not wrong and OWN & set(drawing.look):
        _repeated(full_look(drawing.look), _neighbours(asked.file))
    return wrong


def _brand(asked):
    if not asked.file.is_dir():
        return _fail([f"{asked.file} isn't a folder."])
    for kind, lines in brand(asked.file).items():
        print("\n  ".join([f"{kind}:", *(lines or ["none found"])]))


def _looks(asked):
    drawing = _open(asked.file)
    if unsafe := looks_problems(drawing):
        return _fail(unsafe)
    looks = [full_look(look, drawing.groups) for _, look in options(drawing)]
    if len(looks) < 2:
        return _fail(['To choose, people need two or three looks: one in "look", more in "looks".'])
    out = asked.out or asked.file.with_name(f"{asked.file.stem}-looks.svg")
    _save(out, board(drawing, compose(drawing)))
    print(f"Saved {out}")
    others = _neighbours(asked.file)
    for n, look in enumerate(looks, 1):
        best = f" (recommended: {look['why']})" if look["why"] else ""
        print("\n".join([f"{n}. {look['name']}{best}", *look_notes(look)]))
        _repeated(look, others)
        for m, other in enumerate(looks[n:], n + 1):
            if why := too_close(look, other):
                print(f"Looks {n} and {m} are too close: {why}. Make one of them again.")
    if sum(bool(look["why"]) for look in looks) != 1:
        print('Recommend exactly one: give it a "why", one short sentence.')


def _neighbours(path):
    """The looks of the other drawings in this folder: {file name: full look}."""
    found = {}
    for one in sorted(path.resolve().parent.glob("*.json"))[:60]:
        if one.stem == path.stem or one.stat().st_size > 2_000_000:
            continue
        try:
            look = json.loads(one.read_text(encoding="utf-8")).get("look")
        except (OSError, ValueError, AttributeError):
            continue  # some other file
        if isinstance(look, dict) and OWN & set(look) and not look_problems(look):
            found[one.name] = full_look(look)
    return found


def _repeated(look, others):
    if name := like_another(look, others):
        print(
            f"{look['name']}: {name} has almost the same colours or boxes. If the two belong "
            "together, give them the very same look. If not, begin with another thing."
        )


def _choose(asked):
    drawing = _open(asked.file)
    taken, look = mixed(drawing, asked.number, asked.colours, asked.icons)
    # The other looks stay, so people can still switch in the page.
    left = {}
    for n, (id_, other) in enumerate(options(drawing), 1):
        if id_ != taken:
            bare = {name: value for name, value in other.items() if name not in ("icons", "why")}
            left[f"look-{n}" if id_ == "look" else id_] = bare
    drawing.look = drawing.source["look"] = look
    drawing.looks = drawing.source["looks"] = left
    kept = Path(KEPT)
    kept.parent.mkdir(exist_ok=True)
    _save(kept, to_keep(look))
    said = [f"Took {look.get('name', 'the look')}. The project remembers it in {KEPT}."]
    if asked.file.suffix != ".json":
        return _draw(drawing, asked.file, said)
    _save(asked.file, to_text(drawing.source))
    print("\n".join([*said, f"Saved {asked.file}. Now make the page from it."]))


def _show(asked):
    data = _read(asked.file)[0].source
    try:
        print(json.dumps(piece(data, asked.id), ensure_ascii=False, separators=(",", ":")))
    except KeyError:
        return _fail([f'There is no "{asked.id}". The parts are: {", ".join(data["parts"])}.'])


def _change(asked):
    try:
        patch = json.loads(asked.patch)
    except json.JSONDecodeError as error:
        return _fail([f"The change isn't valid JSON ({error.msg}, character {error.pos})."])
    if not isinstance(patch, dict):
        return _fail(
            ['The change must be an object, like {"parts": {"api": {"name": "Shop API"}}}.']
        )
    before, copied = _read(asked.file)
    data, said = change(before.source, patch)
    after = _open(asked.file, json.dumps(data))
    if not said:
        print("Nothing changed.")
        return 0
    said = [*copied, *said]
    if unsafe := looks_problems(after):
        return _fail(unsafe)
    # Everything is saved before the first word, because a reader may close the pipe early.
    if not asked.dry and asked.file.suffix == ".json":
        _save(asked.file, to_text(data))
    elif not asked.dry:
        said += _change_beside(asked.file.with_suffix(".json"), before.source, patch)
        return _draw(after, asked.file, said)
    print("\n".join(said))


def _change_beside(path, page, patch):
    """The data file that made this page changes too. An old one would bring back the old page.
    Returns what to say about it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict) or "parts" not in data:
        return []
    if piece(data) == piece(page):
        _save(path, to_text(change(data, patch)[0]))
        return [f"Saved {path} too."]
    return [
        f"{path} is not the same as the page, so nothing changed there. "
        "`export PAGE json` writes the page's own data."
    ]


def _without(asked):
    drawing = _read(asked.file)[0]
    all_ = places(drawing)
    known = {under(path, id_) for path, place in all_.items() for id_ in place.drawing.parts}
    if wrong := [id_ for id_ in asked.ids if id_ not in known]:
        parts = f"The parts are: {', '.join(drawing.parts)}."
        if len(all_) > 1:
            parts += f" Some hold more parts: {', '.join(path for path in all_ if path)}."
        return _fail([*(f'There is no part "{id_}".' for id_ in wrong), parts])
    off = set(asked.ids)
    # The big drawing first, then the smaller ones on the way down to what doesn't work.
    around = {place.path for id_ in off for place in trail(all_, id_.rpartition("/")[0])}
    for path, place in all_.items():
        if path and path not in around:
            continue
        before = f"Inside {name_of(all_, place)}, " if path else ""
        for run in place.drawing.runs.values():
            end = walk_nested(all_, path, run, off)
            more = (
                f" at step {run.steps[end.end].number}{where(end)}" if end.end is not None else ""
            )
            because = "; ".join(why(end))
            print(f"{before}{run.name}: {end.result}{more}{because and f' ({because})'}")
    if not drawing.runs:
        print("There are no runs in this drawing yet.")


def _check(asked):
    drawing = _open(asked.file)
    wrong, know = [], []
    if asked.sources:
        if not asked.sources.is_dir():
            return _fail([f"{asked.sources} isn't a folder."])
        wrong, know = report(look_up(drawing, asked.sources))
    return _report(drawing, _sheets(drawing), wrong, know)


def _compare(asked):
    before, after = _open(asked.file), _open(asked.new)
    if asked.inside:
        before, after = (standing_alone(one, asked.inside) for one in (before, after))
    found = compare(before, after)
    lines = [*say(found), *stops(found), *unsaid(found)]
    for title, one in found.inner:
        lines += [f'In "{title}": {line}' for line in (*say(one), *stops(one), *unsaid(one))]
    print("\n".join(lines))
    if asked.out:
        drawing, sheet = together(found, asked.tall)
        if unsafe := looks_problems(drawing):
            return _fail(unsafe)
        _save(asked.out, redline(found, drawing, sheet, full_look(drawing.look, drawing.groups)))
        print(f"Saved {asked.out}")


def _export(asked):
    drawing = _open(asked.file)
    if asked.inside:
        drawing = standing_alone(drawing, asked.inside)
    if asked.tall:
        drawing.shape, drawing.places = "tall", {}
    out = asked.out or asked.file.with_suffix(f".{ENDINGS[asked.format]}")
    if asked.format == "json":
        text = to_text(drawing.source)
    else:
        found = looks_problems(drawing)
        if found:
            return _fail(found)
        look = full_look(drawing.look, drawing.groups)
        if asked.view:
            return _export_run(drawing, look, asked, out)
        text = {
            "svg": lambda: paint(drawing, compose(drawing), look),
            "drawio": lambda: to_drawio(
                drawing,
                compose(drawing),
                look,
                inside={id_: (one, compose(one)) for id_, one in drawing.inner.items()},
            ),
            "mermaid": lambda: to_mermaid(drawing, look, drawing.inner),
        }[asked.format]()
    _save(out, text)
    print(f"Saved {out}")


def _export_run(drawing, look, asked, out):
    run = drawing.runs.get(asked.run) if asked.run else main_run(drawing)
    if not run or asked.format != "svg":
        known = ", ".join(drawing.runs) or "none yet"
        return _fail([f"A view is an SVG of one run. The runs are: {known}."])
    _save(out, VIEWS[asked.view](drawing, run, look))
    print(f"Saved {out}")


def _draw(drawing, out, said=()):
    unsafe = looks_problems(drawing)
    if unsafe:
        return _fail(unsafe)
    sheets, grown = _sheets(drawing), False
    for one, sheet in zip(levels(drawing), sheets, strict=True):
        now = {id_: [box.x, box.y] for id_, box in sheet.boxes.items()}
        grown |= one.sizes < SIZES and any(now[k] != at[:2] for k, at in one.places.items())
        by_hand = {id_ for id_, place in one.places.items() if len(place) > 2}
        one.source["sizes"] = SIZES
        one.source["places"] = {
            id_: [*place, *(["you"] if id_ in by_hand else [])] for id_, place in now.items()
        }
    checked = seen(drawing, Path.cwd())
    drawing.source.pop("checked", None)
    if checked:
        drawing.source["checked"] = checked
    _save(out, to_page(drawing, sheets[0], sheets[1:]))
    print("\n".join([*said, f"Saved {out}"]))
    if grown:
        print("The boxes are bigger now, so the old places moved apart once.")
    if 0 in checked.values():
        print("Some facts aren't in their file in these words. See: check FILE --sources .")
    return _report(drawing, sheets)


def _sheets(drawing):
    """Every drawing with its boxes and lines in their places: the big one, then the smaller."""
    return [compose(one) for one in levels(drawing)]


def _report(drawing, sheets, wrong=(), know=()):
    all_ = list(zip(levels(drawing), sheets, strict=True))
    found = [*_each(problems, all_), *wrong]
    for line in found:
        print(f"Fix: {line}")
    if not found:
        print("All checks passed.")
    for line in (*_each(notes, all_), *nest_notes(drawing), *know):
        print(line)
    return 1 if found else 0


def _each(look, all_):
    """What a check says about each drawing. The look is the same everywhere, so it says it once."""
    found = []
    for n, (one, sheet) in enumerate(all_):
        lines = [line for line in look(one, sheet) if line not in found]
        found += [f'In "{one.title}": {line}' for line in lines] if n else lines
    return found


def _open(path, text=None, new=False):
    """The drawing with its icon and font files. They are beside the data, or where this runs."""
    folders = path.resolve().parent, Path.cwd()
    drawing, said = _read(path, text)
    if found := secrets(drawing.source):
        raise DrawingError(found)
    said += remembered(drawing, folders) if new else []
    said += bring_icons(drawing, folders)
    if drawing.look.get("fonts"):
        drawing.look, more = bring_fonts(drawing.look, folders)
        drawing.source["look"] = drawing.look
        said += more
    for id_, look in drawing.looks.items():
        drawing.looks[id_], more = bring_fonts(look, folders)
        said += more
    print(*said, sep="\n", end="\n" if said else "")
    return drawing


def _read(path, text=None):
    """The drawing without its files, and what to say about smaller drawings that were copied in."""
    data = parse(text or _text(path))
    said = bring_inner(data, (path.resolve().parent, Path.cwd())) if isinstance(data, dict) else []
    return build(data), said


def _text(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() not in (".html", ".htm"):
        return text
    data = data_of(text)
    if data is None:
        raise DrawingError([f"{path} isn't a page from sketchif."])
    return data


def _save(path, text):
    draft = path.with_name(path.name + ".part")
    draft.write_text(text, encoding="utf-8")
    draft.replace(path)


def _fail(lines):
    print("\n".join(f"Fix: {line}" for line in lines), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
