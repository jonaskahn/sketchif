#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""The one command of sketchif. It needs Python 3.10 or newer and nothing else."""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from textwrap import fill, indent

sys.path.insert(0, str(Path(__file__).parent))

from engine.brand import brand
from engine.bring import bring
from engine.causes import causes_of, outcome, tell, tops
from engine.change import change, light, piece
from engine.check import notes, problems
from engine.choice import KEPT, a_theme, board, mixed, options, remembered, to_keep
from engine.compare import compare, say, stops, unsaid
from engine.compose import compose
from engine.fonts import bring_fonts
from engine.found import MOST_BYTES
from engine.icons import bring_icons
from engine.join import GONE, SIDES, join, way
from engine.look import MOVES, full_look, has_look, look_problems, looks_problems
from engine.model import DrawingError, build, parse
from engine.nest import (
    bring_inner,
    levels,
    name_of,
    nest_notes,
    places,
    standing_alone,
    stop_at,
    trail,
    under,
    walk_nested,
    why,
)
from engine.paint import paint
from engine.place import SIZES
from engine.plan import find_row, late_words, length, placed
from engine.redline import redline, together
from engine.rider import riders
from engine.rules import says
from engine.secrets import secrets
from engine.sources import look_up, report, seen
from engine.taste import like_another, look_notes, too_close
from engine.views import VIEWS, things
from engine.words import speaking
from formats.data import to_text
from formats.drawio import to_drawio
from formats.excalidraw import to_excalidraw
from formats.from_drawio import read_drawio
from formats.from_excalidraw import read_excalidraw
from formats.mermaid import to_markdown, to_mermaid
from formats.page import data_of, edits_of, to_page
from formats.worn import look_for_all

# What `--help` says: how to write each command, and what it does.
COMMANDS = {
    "make": (
        "DATA.json [-o PAGE.html] [--prefer page|data]",
        "draw the page. A page with the same data keeps the places of its boxes. What people "
        "changed on the page goes into the data first, and --prefer says who is right when both "
        "changed the same thing",
    ),
    "brand": ("FOLDER", "find the project's logos, icons, colours and fonts"),
    "looks": (
        "FILE [-o LOOKS.svg]",
        "draw `look` and `looks` side by side, to choose from",
    ),
    "choose": (
        "FILE NUMBER|THEME.look.json [--colours NUMBER] [--icons NUMBER]",
        "take a look, a mix of them, or a theme that the page saved, and remember it",
    ),
    "show": (
        "FILE [ID]",
        "print the data without its look, or only one part, link or run. "
        "The ID `look` or `looks` prints the look",
    ),
    "change": (
        "FILE 'JSON' [--dry]",
        "change a piece, draw again, say what changed. The page and the data file beside "
        "it change together. --dry only says it",
    ),
    "import": (
        "FILE [DRAWING | -o NEW.json] [--dry]",
        "bring back what people changed in a draw.io or Excalidraw file that came from DRAWING. "
        "A file from elsewhere becomes a new drawing. --dry only says it",
    ),
    "without": (
        "FILE ID [ID ...]",
        "say which runs still work without these parts, and what these causes lead to",
    ),
    "causes": (
        "FILE [PART]",
        "list the smallest groups of causes that are enough for this fault, the shortest first",
    ),
    "late": (
        "FILE ROW TIME",
        'say what moves in a plan when this row ends so much later, like "1 month"',
    ),
    "check": (
        "FILE [--sources FOLDER]",
        "check the drawing, list what isn't known, and look the facts up in the files there",
    ),
    "compare": (
        "OLD NEW [-o OUT.svg [--tall]] [--inside PLACE]",
        "say what is new, gone or changed, and which missing part stops more now",
    ),
    "export": (
        "FILE svg|drawio|excalidraw|mermaid|json|riders [-o OUT] [--inside PLACE] [--all] "
        f"[--tall] [--bare] [--view {'|'.join(VIEWS)} [--run ID]]",
        "write a file. --view draws one run, --all writes every smaller drawing as an SVG too, "
        "--tall makes the map narrow, --bare leaves the facts, their sources and our own data out "
        "for strangers, and `riders` is a picture of the running icons, to check them",
    ),
}
ABOUT = """FILE is a page or a data file. A page holds its own data. PLACE is a smaller
drawing inside, like sched/filter."""
# A change of these moves no box.
NO_BOX = {"title", "question", "language", "times", "speed", "look", "looks", "audience", "inside"}
ENDINGS = {
    "svg": "svg",
    "drawio": "drawio",
    "excalidraw": "excalidraw",
    "mermaid": "mmd",
    "json": "json",
}
ENDINGS["riders"] = "riders.svg"
# The tools whose files can come back with `import`.
FOR_OTHERS = ("drawio", "excalidraw")


def arguments():
    """What each command understands."""
    parser = argparse.ArgumentParser(
        description=_help(), formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (_, does) in COMMANDS.items():
        one = commands.add_parser(name, description=f"{does}.")
        one.add_argument("file", type=Path)
        if name in ("make", "looks", "compare", "export", "import"):
            one.add_argument("-o", "--out", type=Path)
    commands.choices["make"].add_argument(
        "--prefer", choices=SIDES, help="who is right when both changed the same thing"
    )
    commands.choices["choose"].add_argument(
        "look",
        metavar="number",
        help="the number in the picture, or a file that the page saved as its theme",
    )
    for name in ("colours", "icons"):
        commands.choices["choose"].add_argument(f"--{name}", type=int, metavar="NUMBER")
    commands.choices["show"].add_argument("id", nargs="?")
    commands.choices["change"].add_argument("patch")
    commands.choices["import"].add_argument("drawing", type=Path, nargs="?")
    for name in ("change", "import"):
        commands.choices[name].add_argument(
            "--dry", action="store_true", help="only say what would change"
        )
    commands.choices["check"].add_argument(
        "--sources", type=Path, metavar="FOLDER", help="look every fact up in the files here"
    )
    commands.choices["without"].add_argument("ids", nargs="+")
    commands.choices["late"].add_argument("row")
    commands.choices["late"].add_argument("time")
    commands.choices["causes"].add_argument("part", nargs="?")
    commands.choices["export"].add_argument(
        "--view", choices=VIEWS, help="draw one run instead of the map (only svg)"
    )
    commands.choices["export"].add_argument("--run", help="which run, and not the first one")
    commands.choices["export"].add_argument(
        "--all", action="store_true", help="every smaller drawing as a file of its own (only svg)"
    )
    commands.choices["export"].add_argument(
        "--bare", action="store_true", help="only what people see, for a file that goes to others"
    )
    commands.choices["compare"].add_argument("new", type=Path)
    commands.choices["export"].add_argument("format", choices=ENDINGS)
    for name in ("compare", "export"):
        commands.choices[name].add_argument(
            "--inside", metavar="PLACE", help='a smaller drawing, like "sched/filter"'
        )
        commands.choices[name].add_argument(
            "--tall", action="store_true", help="arrange it again, for a phone or a document"
        )
    return parser


def main(words=None):
    """Run one command. The answer is 0 when all is well and 1 when something must be fixed."""
    asked = arguments().parse_args(words)
    sys.setrecursionlimit(20_000)  # each drawing inside another one is a few calls deeper
    try:
        return globals()[f"_{asked.command}"](asked) or 0
    except DrawingError as error:
        return _fail(error.problems)
    except BrokenPipeError:
        raise  # nobody reads the rest, and that is no problem of the file
    except (OSError, UnicodeError) as error:
        return _fail([f"Can't use this file: {error}"])


def _help():
    rows = [
        f"  {name} {how}\n{indent(fill(does, 88), ' ' * 6)}"
        for name, (how, does) in COMMANDS.items()
    ]
    return "\n".join([__doc__, "", *rows, "", ABOUT])


def _make(asked):
    out = asked.out or asked.file.with_suffix(".html")
    own = asked.file.suffix != ".json"  # a page is drawn again from its own data
    data = asked.file.with_suffix(".json") if own else asked.file
    _tell(_settle(data, asked.file if own else out, asked.prefer))
    drawing = _open(asked.file, new=True)
    page = _beside(out) if out != asked.file else None
    sheets = None
    if page and not has_look(drawing.look) and has_look(page.get("look")):
        # The data is older than 0.12, when a look could be missing. The page has what people saw.
        drawing.look = drawing.source["look"] = {**page["look"], **drawing.look}
    if page and piece(page) == piece(drawing.source):
        # The same boxes as before are drawn as before, down to each arrow.
        sheets, old = _sheets(drawing), build(page)
        if not _same_places(sheets, old):
            _keep_places(drawing, old)
            sheets = None
    wrong = _draw(drawing, out, sheets=sheets)
    if page and _moved(page, drawing.source):
        print("The boxes have new places, because the data is new. `change` keeps every box.")
    if not wrong:
        _repeated(full_look(drawing.look), _neighbours(asked.file))
    return wrong


def _tell(said):
    print(*said, sep="\n", end="\n" if said else "")


def _settle(data, page, prefer=None, dry=False):
    """People change a drawing on its page. Before the script draws that page again, it takes those
    changes into the data beside it. When both sides changed the same thing, it saves nothing and
    says what it is. Returns what to tell."""
    if data == page or not data.exists() or not page.exists():
        return []
    text = page.read_text(encoding="utf-8")
    edits = edits_of(text)
    if not edits:
        return []
    there = _read(data)[0].source
    joined = join(there, edits, _read(page, data_of(text))[0].source, prefer)
    if joined.clashes:
        raise DrawingError([*(_clash(one, data) for one in joined.clashes), _who_is_right(data)])
    said = [f"Left out: {one}." for one in joined.lost]
    if joined.took:
        many = f"{joined.took} change{'s' if joined.took > 1 else ''}"
        said = [f"Took {many} that people made on {page}.", *joined.said, *said]
        if found := secrets(joined.data):
            raise DrawingError(found)
        if not dry:
            _save(data, to_text(joined.data))
    return said


def _clash(one, data):
    path, old, new, now = one

    def words(value):
        text = "nothing" if value is GONE else json.dumps(value, ensure_ascii=False)
        return text if len(text) < 80 else f"{text[:76]} ..."

    return (
        f"{way(path)}: the page has {words(new)}, {data} has {words(now)}, "
        f"and before it was {words(old)}."
    )


def _who_is_right(data):
    return (
        "Nothing is saved. Ask the user which one is right. Write that one into "
        f"{data}, or run `make {data}` with --prefer page or --prefer data for all of them."
    )


def _same_places(sheets, page):
    return all(
        {id_: [box.x, box.y] for id_, box in sheet.boxes.items()}
        == {id_: place[:2] for id_, place in one.places.items()}
        for sheet, one in zip(sheets, levels(page), strict=True)
    )


def _keep_places(drawing, page):
    """Take the places from the page. A place that the data names comes first."""
    for one, old in (
        (drawing, page),
        *((drawing.inner[id_], page.inner[id_]) for id_ in page.inner),
    ):
        one.places = {**old.places, **one.places}
        one.sizes = max(one.sizes, old.sizes)


def _moved(old, new):
    """True when a box of the old page stands somewhere else now."""
    before, after = (data.get("places") or {} for data in (old, new))
    return any(after[id_][:2] != at[:2] for id_, at in before.items() if id_ in after)


def _beside(path):
    """The data of a page or a data file that lies beside another one. None: it isn't ours."""
    try:
        return _read(path)[0].source
    except (OSError, ValueError, DrawingError):
        return None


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
        return _fail(['To choose, people need two to nine looks: one in "look", more in "looks".'])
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
        if has_look(look) and not look_problems(look):
            found[one.name] = full_look(look)
    return found


def _repeated(look, others):
    if name := like_another(look, others):
        print(
            f"{look['name']}: {name} has almost the same colours or boxes. If the two belong "
            "together, give them the very same look. If not, begin with another thing."
        )


def _choose(asked):
    _tell(_settle_pair(asked.file))
    drawing = _open(asked.file)
    look = _take(drawing, asked)
    kept = Path(KEPT)
    kept.parent.mkdir(exist_ok=True)
    _save(kept, to_keep(look))
    said = [f"Took {look.get('name', 'the look')}. The project remembers it in {KEPT}."]
    if asked.file.suffix == ".json":
        _save(asked.file, to_text(drawing.source))
        print("\n".join([*said, f"Saved {asked.file}. Now make the page from it."]))
        return 0
    path = asked.file.with_suffix(".json")
    data = _beside(path)
    if data and piece(data) == piece(drawing.source):
        own, packs = ((data.get("look") or {}).get(name) or {} for name in ("icons", "packs"))
        data["look"] = {**light(drawing.look), **({"packs": packs} if packs else {})}
        # What `icons/icons.json` knows stays there.
        icons = {k: v for k, v in (data["look"].pop("icons", None) or {}).items() if k in own}
        data["look"] |= {"icons": icons} if icons else {}
        if not packs:
            data["look"].pop("packs", None)
        data["looks"] = {id_: light(one) for id_, one in drawing.looks.items()}
        _save(path, to_text(data))
        said.append(f"Saved {path} too.")
    elif data:
        said.append(_not_the_same(path))
    return _draw(drawing, asked.file, said)


def _take(drawing, asked):
    """Put the chosen look in front. The other ones stay, so people can still switch in the page."""
    if asked.look.isdigit():
        taken, look = mixed(drawing, int(asked.look), asked.colours, asked.icons)
    else:
        if asked.colours or asked.icons:
            raise DrawingError(["--colours and --icons mix looks by their numbers, not files."])
        taken, look = None, a_theme(_text(Path(asked.look)), drawing)
    left = {}
    for n, (id_, other) in enumerate(options(drawing), 1):
        if id_ != taken:
            bare = {name: value for name, value in other.items() if name not in ("icons", "why")}
            for name in MOVES:
                if bare.get(name) == look.get(name):
                    bare.pop(name, None)
            left[f"look-{n}" if id_ == "look" else id_] = bare
    drawing.look = drawing.source["look"] = look
    drawing.looks = drawing.source["looks"] = left
    return look


def _not_the_same(path):
    return (
        f"{path} is not the same as the page, so nothing changed there. "
        "`export PAGE json` writes the page's own data."
    )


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
    settled = _settle_pair(asked.file, asked.dry)
    before, copied = _read(asked.file)
    copied = [*settled, *copied]
    data, said = change(before.source, patch)
    after = _open(asked.file, json.dumps(data))
    if not said:
        print(*settled, "Nothing changed.", sep="\n")
        return 0
    return _keep(asked.file, before, after, data, patch, [*copied, *said], asked.dry)


def _settle_pair(file, dry=False):
    """The same for a command that names one of the two files."""
    if file.suffix == ".json":
        return _settle(file, file.with_suffix(".html"), dry=dry)
    return _settle(file.with_suffix(".json"), file, dry=dry)


def _keep(file, before, after, data, patch, said, dry):
    """Save a change in the drawing, and in the page or the data file beside it. `before` and
    `after` are the drawing, and `data` is the new data."""
    is_data = file.suffix == ".json"
    # Data can wait for its look. A page can't.
    if (has_look(after.look) or not is_data) and (unsafe := looks_problems(after)):
        return _fail(unsafe)
    path = file.with_suffix(".html" if is_data else ".json")
    other = _beside(path)
    same = other and piece(other) == piece(before.source)
    new = change(other, patch)[0] if same else None
    if dry:
        print("\n".join(said))
        return 0
    # Everything is saved before the first word, because a reader may close the pipe early.
    if is_data:
        _save(file, to_text(data))
        if same:
            return _draw(_load(path, json.dumps(new))[0], path, [*said, f"Saved {file}."])
        if other:
            said.append(f"{path} is another version, so it stays as it is. `make` draws it again.")
        elif set(patch) - NO_BOX:
            said.append(f"There is no page {path}, so the next page arranges all boxes anew.")
        print("\n".join(said))
        return 0
    if same:
        _save(path, to_text(new))
        said.append(f"Saved {path} too.")
    elif other:
        said.append(_not_the_same(path))
    return _draw(after, file, said)


def _import(asked):
    text = _outside(asked.file)
    found = (read_excalidraw if text.lstrip("\ufeff \r\n").startswith("{") else read_drawio)(text)
    path = asked.drawing or (None if asked.out else _came_from(asked.file, found))
    if path and asked.out:
        return _fail(["Name the drawing or a new file, not both."])
    if not path:
        return _import_new(asked, found)
    settled = _settle_pair(path, asked.dry)
    before, copied = _read(path)
    copied = [*settled, *copied]
    brought = bring(found, before.source)
    told = [*(f"Ask the user: {line}" for line in brought.asks), *brought.notes, *_left(brought)]
    if brought.data is None:
        print("\n".join([*copied, "Nothing changed.", *told]))
        return 0
    if unsafe := secrets(brought.data):
        return _fail(_hushed(unsafe))
    after = _open(path, json.dumps(brought.data))
    said = [*copied, *brought.said, *told]
    return _keep(path, before, after, brought.data, brought.patch, said, asked.dry)


def _outside(path):
    """The text of a file from another tool. It's only material, and it can't be too big."""
    if path.stat().st_size > MOST_BYTES:
        raise DrawingError([f"{path} is too big. {MOST_BYTES // 1024 // 1024} MB is the limit."])
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise DrawingError(
            [f"{path} isn't text. Save it there as a file, not a picture."]
        ) from None


def _came_from(path, found):
    """The page or the data beside a file of ours, when both have the same drawing."""
    if found.copy is None:
        return None
    for ending in (".html", ".json"):
        beside = path.with_suffix(ending)
        data = _beside(beside)
        if data and set(data["parts"]) & set(found.copy["data"].get("parts") or ()):
            return beside
    raise DrawingError(
        [f"Which drawing is {path} from? Name it: import {path} DRAWING.html. Or: -o NEW.json."]
    )


def _hushed(unsafe):
    """New ids come from the words in the file, so a place could repeat the secret."""
    return [*dict.fromkeys(f"A text in this file{x[x.index(' looks like') :]}" for x in unsafe)]


def _import_new(asked, found):
    out = asked.out or asked.file.with_suffix(".json")
    brought = bring(found, name=asked.file.stem, source=asked.file.name)
    files = {out: brought.data}
    files |= {out.with_name(f"{out.stem}-{id_}.json"): one for id_, one in brought.others.items()}
    if there := [path for path in files if path.exists()]:
        return _fail([f"{there[0]} is there already. Name another file with -o."])
    for data in files.values():
        if unsafe := secrets(data):
            return _fail(_hushed(unsafe))
        build(data)
    said = [*map(_much, files.values()), *brought.said, *brought.notes, *_left(brought)]
    if not asked.dry:
        for path, data in files.items():
            _save(path, to_text(data))
            said.append(f"Saved {path}. It has no look yet, so make one before you draw it.")
    print("\n".join(said))
    return 0


def _much(data):
    """How much came in, so that people can compare it with what they see in the other tool."""
    all_ = [data, *data.get("inner", {}).values()]
    boxes, arrows = (sum(len(one.get(name, {})) for one in all_) for name in ("parts", "links"))
    return f'"{data["title"]}": boxes {boxes}, arrows {arrows}, drawings {len(all_)}.'


def _left(brought):
    """What can't come in, in one line. Nothing goes away without a word."""
    if not brought.left:
        return []
    nouns = re.compile("note|picture|shape|line|frame|colour|drawing|arrow|number|page")
    many = {what: nouns.sub(lambda noun: f"{noun[0]}s", what, count=1) for what in brought.left}
    things = [f"{n} {what if n == 1 else many[what]}" for what, n in brought.left.items()]
    more = " The look belongs to the page." if brought.left["new colour"] else ""
    return [f"Left out: {', '.join(things)}.{more}"]


def _without(asked):
    drawing = _read(asked.file)[0]
    all_ = places(drawing)
    if wrong := _no_parts(drawing, all_, asked.ids):
        return _fail(wrong)
    off, said = set(asked.ids), 0
    # The big drawing first, then the smaller ones on the way down to what doesn't work.
    around = {place.path for id_ in off for place in trail(all_, id_.rpartition("/")[0])}
    for path, place in all_.items():
        if path and path not in around:
            continue
        before = f"Inside {name_of(all_, place)}, " if path else ""
        here = {id_ for id_ in place.drawing.parts if under(path, id_) in off}
        for line in outcome(place.drawing, here):
            said += 1
            print(f"{before}{line}")
        for run in place.drawing.runs.values():
            end = walk_nested(all_, path, run, off)
            because = "; ".join(why(end))
            print(
                f"{before}{run.name}: {end.result}{stop_at(run, end)}{because and f' ({because})'}"
            )
    if not drawing.runs and not said:
        print("There are no runs in this drawing yet.")


def _late(asked):
    plan, id_, several = find_row(_read(asked.file)[0], asked.row)
    takes = length(asked.time)
    if not takes or not takes[0]:
        return _fail([f'"{asked.time}" isn\'t a time of a plan. Write it like "2 weeks".'])
    place = placed(plan).get(id_)
    if not place or place.open:
        return _fail([f"Nobody knows yet when {plan.rows[id_].name} ends, so nothing can move."])
    print("\n".join(late_words(plan, id_, takes, several)))


def _no_parts(drawing, all_, ids):
    """What to say about ids that no part has, here or in a smaller drawing."""
    known = {under(path, id_) for path, place in all_.items() for id_ in place.drawing.parts}
    if not (wrong := [id_ for id_ in ids if id_ not in known]):
        return []
    parts = f"The parts are: {', '.join(drawing.parts)}."
    if len(all_) > 1:
        parts += f" Some hold more parts: {', '.join(path for path in all_ if path)}."
    return [*(f'There is no part "{id_}".' for id_ in wrong), parts]


def _causes(asked):
    drawing = _read(asked.file)[0]
    all_ = places(drawing)
    ids = [asked.part] if asked.part else tops(drawing)
    if wrong := _no_parts(drawing, all_, ids):
        return _fail(wrong)
    if not ids:
        return _fail(['No part says what it "needs", so there are no causes to look at.'])
    for whole in ids:
        path, _, id_ = whole.rpartition("/")
        one = all_[path].drawing
        if not causes_of(one).get(id_):
            return _fail([f'{one.parts[id_].name} has no causes here, or nobody said its "needs".'])
        print("\n".join(tell(one, id_)))


def _check(asked):
    drawing = _open(asked.file)
    wrong, know = [], []
    if asked.sources:
        if not asked.sources.is_dir():
            return _fail([f"{asked.sources} isn't a folder."])
        wrong, know = report(look_up(drawing, asked.sources))
    if not has_look(drawing.look):
        know = [*know, says("l_none")]
    return _report(drawing, _sheets(drawing), wrong, know)


def _compare(asked):
    if asked.tall and not asked.out:
        return _fail(["--tall is for the picture, so it needs -o OUT.svg."])
    before, after = _open(asked.file), _open(asked.new)
    if asked.inside:
        before, after = (standing_alone(one, asked.inside) for one in (before, after))
    found = compare(before, after)
    lines = [*say(found), *stops(found), *unsaid(found)]
    for title, one in found.inner:
        lines += [f'In "{title}": {line}' for line in (*say(one), *stops(one), *unsaid(one))]
    print("\n".join(lines))
    if asked.out:
        # The lines above are for the agent. The picture speaks the language of the drawing.
        with speaking(after.language):
            found = compare(before, after)
            drawing, sheet = together(found, asked.tall)
            if unsafe := looks_problems(drawing):
                return _fail(unsafe)
            look = full_look(drawing.look, drawing.groups)
            _save(asked.out, redline(found, drawing, sheet, look))
        print(f"Saved {asked.out}")


def _export(asked):
    drawing = _open(asked.file)
    if wrong := list(_no_effect(asked)):
        return _fail(wrong)
    if asked.inside:
        drawing = standing_alone(drawing, asked.inside)
    if asked.tall:
        drawing.shape, drawing.places = "tall", {}
    out = asked.out or asked.file.with_suffix(_ending(asked, drawing))
    if asked.format == "json":
        text = to_text(drawing.source)
    else:
        bare = asked.format == "mermaid" and not has_look(drawing.look)
        if not bare and (found := looks_problems(drawing)):
            return _fail(found)
        look = None if bare else full_look(drawing.look, drawing.groups)
        if asked.view:
            return _export_run(drawing, look, asked, out)
        if asked.all:
            return _export_all(drawing, look, out)
        text = {
            "svg": lambda: paint(drawing, compose(drawing), look),
            "drawio": lambda: to_drawio(*_for_others(drawing), asked.bare),
            "excalidraw": lambda: to_excalidraw(*_for_others(drawing), asked.bare),
            "mermaid": lambda: _mermaid(drawing, look and look_for_all(drawing), out),
            "riders": lambda: riders(look),
        }[asked.format]()
    _save(out, text)
    print(f"Saved {out}")


def _ending(asked, drawing):
    """Several Mermaid drawings can only stand together in a text, like a README."""
    several = asked.format == "mermaid" and drawing.inner
    return ".md" if several else f".{ENDINGS[asked.format]}"


def _for_others(drawing):
    """What a tool that draws again needs: every drawing with its places, and the full look."""
    inside = {id_: (one, compose(one)) for id_, one in drawing.inner.items()}
    return drawing, compose(drawing), look_for_all(drawing), inside


def _mermaid(drawing, look, out):
    if out.suffix == ".md" or (drawing.inner and out.suffix not in (".mmd", ".mermaid")):
        return to_markdown([drawing, *drawing.inner.values()], look)
    if drawing.inner:
        print(
            f"{out.name} can hold one drawing, so the smaller ones aren't in it. Take a .md file."
        )
    return to_mermaid(drawing, look)


def _no_effect(asked):
    """Options that would change nothing. Silence would look like an answer."""
    if asked.tall and (asked.view or asked.format in ("json", "riders")):
        yield "--tall is for the map. Nothing else has a wide or tall form."
    if asked.run and not asked.view:
        yield f"--run needs --view {' or --view '.join(VIEWS)}."
    if asked.all and (asked.view or asked.format != "svg"):
        yield "--all is for the SVG of the map. Every other file holds all the drawings anyway."
    if asked.bare and asked.format not in FOR_OTHERS:
        yield f"--bare is for {' and '.join(FOR_OTHERS)}. The other files hold no copy of the data."


def _export_all(drawing, look, out):
    """Every drawing as an SVG that stands alone, because one picture can't open another one. A
    drawing in two boxes is one file."""
    ways = {id(place.drawing): path for path, place in reversed(places(drawing).items()) if path}
    files = {out: drawing}
    for id_, one in drawing.inner.items():
        path = out.with_name(f"{out.stem}-{id_}{out.suffix}")
        files[path] = standing_alone(drawing, ways[id(one)])
    for path, one in files.items():
        _save(path, paint(one, compose(one), look))
        print(f"Saved {path}")


def _export_run(drawing, look, asked, out):
    view, all_ = VIEWS[asked.view], things(drawing, asked.view)
    one = all_.get(asked.run) if asked.run else next(iter(all_.values()), None)
    if not one or asked.format != "svg":
        what, known = "run" if view.table == "runs" else "entry", ", ".join(all_) or "none yet"
        return _fail([f"A view is an SVG of one {what}. The {view.table} are: {known}."])
    _save(out, view.paint(drawing, one, look))
    print(f"Saved {out}")


def _draw(drawing, out, said=(), sheets=None):
    unsafe = looks_problems(drawing)
    if unsafe:
        return _fail(unsafe)
    sheets, grown = sheets or _sheets(drawing), False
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
    """The drawing with its files. It says what is missing."""
    drawing, said = _load(path, text, new)
    print(*said, sep="\n", end="\n" if said else "")
    return drawing


def _load(path, text=None, new=False):
    """The drawing with its icon and font files. They are beside the data, or where this runs."""
    folders = path.resolve().parent, Path.cwd()
    drawing, said = _read(path, text)
    if found := secrets(drawing.source):
        raise DrawingError(found)
    more = remembered(drawing, folders)  # so an export of the data looks like its page
    said += more if new else []
    said += bring_icons(drawing, folders)
    if drawing.look.get("fonts"):
        drawing.look, more = bring_fonts(drawing.look, folders)
        drawing.source["look"] = drawing.look
        said += more
    for id_, look in drawing.looks.items():
        drawing.looks[id_], more = bring_fonts(look, folders)
        said += more
    return drawing, said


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
    try:
        answer = main()
        sys.stdout.flush()
    except BrokenPipeError:
        # `| head` closed the pipe. Everything is saved, and Python may not complain at the end.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        answer = 0
    sys.exit(answer)
