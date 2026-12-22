# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Bring a drawing back from another tool.

A reader says what is in the file (`found.py`). This module alone decides what it means. A file of
ours has a copy of the data as it was when it went out. So only what people changed there becomes a
change, `change.py` does the rest, and ids, facts and steps stay. A file from elsewhere becomes a
new drawing, and nothing in it is guessed.
"""

import copy
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from . import counts
from .change import change
from .found import fact_names, line, said, words_of_facts
from .model import DEEPEST, PART_ID, DrawingError, build
from .nest import places
from .place import SIZES, UNIT, part_size
from .runs import numbers
from .words import listed, say, speaking, words_of

YOU = "you said"
GONE = object()
# What a copy of the data does that somebody broke by hand.
BROKEN = (AttributeError, KeyError, TypeError, ValueError, OverflowError, re.error)
LONGEST = 160
NUMBERS = re.compile(r"^\d+[a-z]?(, \d+[a-z]?)*(: |$)")


@dataclass
class Brought:
    """What comes out: the new data (None when nothing changed) and the patch that made it, what
    changed, the questions for the user, notes, what was left out, and the drawings that are too
    deep or stand alone."""

    data: dict | None = None
    patch: dict = field(default_factory=dict)
    said: list[str] = field(default_factory=list)
    asks: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    left: Counter = field(default_factory=Counter)
    others: dict[str, dict] = field(default_factory=dict)


class Refused(DrawingError):
    """The copy in the file is good, but something else is in the way."""


@dataclass
class Difference:
    """One thing that isn't as it was: where it is, what it was and what it is now. GONE means that
    it isn't there. `says` tells people."""

    path: tuple
    old: object
    new: object
    says: str


def bring(found, target=None, name="Untitled", source=None):
    """The drawing in a file. `target` is the data that it came from, when that one still exists.
    `source` is the name of the file, for the facts of a file from elsewhere."""
    if found.copy is None:
        if target is not None:
            raise DrawingError([_no_copy(found)])
        return _New(found, name, source).all()
    base = found.copy["data"]
    try:
        compared = _Compared(found, build(copy.deepcopy(base)), base, target)
    except Refused:
        raise
    except (*BROKEN, DrawingError) as error:
        raise DrawingError(
            ["The copy of the data in this file is broken, so nothing comes back."]
        ) from error
    if target is not None:
        return compared.onto(target)
    brought = compared.onto(base)
    brought.data = brought.data or copy.deepcopy(base)
    for id_, about in found.copy["levels"].items():
        # A new file has no page that knows the places.
        one = (brought.data.get("inner") or {}).get(id_) if id_ else brought.data
        if one and "places" not in one:
            there = about["places"].items()
            one["places"] = {part: at for part, at in there if part in one["parts"]}
            one["sizes"] = SIZES
    return brought


def _no_copy(found):
    why = (
        "The copy of its data was left out or deleted"
        if found.bare
        else "This file doesn't come from Sketchif"
    )
    return f"{why}, so nobody can say what changed in it. Make a new drawing: -o NEW.json"


# ---------- a file of ours ----------


class _Compared:
    """The file next to the copy that it carries, level by level."""

    def __init__(self, found, drawing, base, target):
        self.found, self.drawing, self.base, self.target = found, drawing, base, target
        self.levels, self.says = (
            found.copy["levels"],
            {**words_of_facts(), **(found.copy.get("says") or {})},
        )
        # The whole file can be one smaller drawing of the target.
        self.root = _root(base, target)
        self.out, self.places = [], {}
        self.asks, self.notes, self.left = [], [], Counter()
        self.mine = {one.own: one for one in found.levels.values() if one.own is not None}
        self.new_levels = {}
        # New ids are new here and in the drawing that the file goes back to.
        self.ids = {
            id_: _ids(_get(base, _stands(id_)), _get(target or {}, self.at(_stands(id_))))
            for id_ in ("", *drawing.inner)
        }
        self.depth = {"": 0}
        for path, place in places(drawing).items():
            ids = [id_ for id_, one in drawing.inner.items() if one is place.drawing]
            self.depth |= {id_: path.count("/") + 1 for id_ in ids}
        self.inner_ids = set(base.get("inner") or {}) | set((target or {}).get("inner") or {})
        if "" not in self.mine:
            raise Refused(["The first page of this file is gone, and it had the big drawing."])
        for own, level in self.mine.items():
            if own == "" or own in drawing.inner:
                _Level(self, own, level).compare()
        for id_, level in found.levels.items():
            if level.own is None and level.things and id_ not in self.new_levels:
                self.left["drawing that no box opens"] += 1

    def inner(self, level_id, own):
        """The id of the drawing that a box in the drawing `own` opens now: an old one, or a new one
        from this file."""
        level = self.found.levels.get(level_id)
        if level is None or not level.things or level.own == "":
            return None
        if level.own is not None:
            return level.own
        if self.depth[own] >= DEEPEST:
            self.left["drawing below the second level"] += 1
            return None
        if level_id not in self.new_levels:
            id_ = _id(level.title, self.inner_ids, "inside")
            self.new_levels[level_id] = id_
            maker = _New(self.found, level.title)
            data = maker.level(level, DEEPEST)
            self.left += maker.left
            self.left["drawing below the second level"] += len(maker.waiting)
            self.add(("inner", id_), GONE, data, f'A new drawing inside: "{level.title or id_}".')
        return self.new_levels[level_id]

    def add(self, path, old, new, says):
        self.out.append(Difference(self.at(path), old, new, says))

    def at(self, path):
        """Where something of the file stands in the drawing that it goes back to."""
        return path if path[:1] == ("inner",) else (*self.root, *path)

    def onto(self, data):
        """Put every difference onto the data. What changed there too is a question."""
        found = Brought(asks=self.asks, notes=self.notes, left=+self.left)
        patch, said = {}, []
        for one in self.out:
            now = _get(data, one.path)
            if _same(now, one.new):
                continue
            if not _same(now, one.old):
                found.asks.append(_ask(one, now))
                continue
            if missing := _missing(data, patch, one):
                found.asks.append(f"{one.says} But {missing} isn't in the drawing any more.")
                continue
            _put(patch, one.path, None if one.new is GONE else one.new)
            said.append(one.says)
        said += self._moves(data, patch, found)
        if not patch:
            return found
        after, lines = change(data, patch)
        # `change` knows what goes with a part or an arrow: the steps on it.
        found.said = [*said, *(one for one in lines if 'run "' in one or "runs: removed" in one)]
        found.data, found.patch = after, patch
        build(copy.deepcopy(after))
        return found

    def _moves(self, data, patch, found):
        """New places. A drawing without any places gets all of them, as the file has them."""
        said = []
        for own, (moved, all_, names) in self.places.items():
            path = self.at(_stands(own))
            here, there = _get(data, (*path, "places")), self.levels[own]["places"]
            here = here if isinstance(here, dict) else {}
            parts = _get(data, (*path, "parts"))
            parts = set(parts) if isinstance(parts, dict) else set()
            changed = _dig(patch, (*path, "parts")) or {}
            parts |= {id_ for id_, one in changed.items() if one}
            gone = {
                id_ for id_, one in (_dig(patch, (*path, "parts")) or {}).items() if one is None
            }
            done = []
            for id_, spot in moved.items():
                if id_ not in parts or id_ in gone:
                    continue
                now, was = here.get(id_), there.get(id_)
                if now and was and list(now[:2]) != list(was[:2]) and list(now[:2]) != spot:
                    place = json.dumps([*spot, "you"])
                    found.asks.append(
                        f"{names[id_]} was moved there and here, so it stays where it is here "
                        f"({_way((*path, 'places', id_))}). The other place is {place}. "
                        "Which one is right?"
                    )
                elif not now or list(now[:2]) != spot:
                    _put(patch, (*path, "places", id_), [*spot, "you"])
                    done.append(id_)
            if done and not here:
                for id_, spot in all_.items():
                    if id_ in parts - gone and id_ not in done:
                        _put(patch, (*path, "places", id_), spot)
                _put(patch, (*path, "sizes"), SIZES)
            old = [names[id_] for id_ in done if id_ in there]
            if old:
                one = self.drawing.inner[own] if own else self.drawing
                where = f' in "{one.title}"' if own or self.root else ""
                said.append(f"Moved{where}: {', '.join(old)}.")
        return said


class _Level:
    """One drawing of ours, as it was and as it is now."""

    def __init__(self, whole, own, level):
        self.whole, self.own, self.level = whole, own, level
        self.was = whole.drawing.inner[own] if own else whole.drawing
        self.data = whole.base["inner"][own] if own else whole.base
        self.about = whole.levels[own]
        self.path = _stands(own)
        self.where = f' (in "{self.was.title}")' if own or whole.root else ""
        self.parts, self.groups = {}, {}  # the id of each shape in the file
        self.again = set()  # new shapes that an earlier import of this file brought already

    def add(self, path, old, new, says):
        self.whole.add((*self.path, *path), old, new, says)

    def compare(self):
        self.whole.left += self.level.left
        self._title()
        self._groups()
        self._parts()
        self._links()
        self._places()
        self._other_words()

    def _title(self):
        old, new = line(self.was.title), line(self.level.title)
        tab = self.level.words.get("tab")
        if new == old and tab and tab != old[:60].strip():
            new = tab
        # Without a title, the id or the box around it was the title in the file.
        same = {old} if self.data.get("title") else {old, self.own}
        if new and new not in same:
            self.add(("title",), self.data.get("title", GONE), new, f'The title is now "{new}".')
        ask = self.level.question
        if ask is not None and ask != line(self.was.question):
            says = f'The question{self.where} is now "{ask}".' if ask else "The question is gone."
            self.add(("question",), self.data.get("question", GONE), ask or GONE, says)

    # ---------- groups and parts ----------

    def _groups(self):
        taken = self.whole.ids[self.own]["groups"]
        shown = {id_ for id_ in self.was.groups if self._used(id_)}
        for key, one in self.level.groups.items():
            known = one.own if one.own in shown else self._there("groups", _name(one), taken)
            self.groups[key] = known or _id(_name(one), taken, "group")
        for key, one in self.level.groups.items():
            id_, name = self.groups[key], _name(one)
            up = self.groups.get(one.group)
            if id_ in self.again:
                continue
            if one.own not in shown:
                entry = {"name": name, **({"in": up} if up else {})}
                self.add(("groups", id_), GONE, entry, f'New group{self.where}: "{name}".')
                continue
            old = self.was.groups[id_]
            if name and name != line(old.name):
                says = f'The group "{old.name}"{self.where} is now called "{name}".'
                self._field("groups", id_, "name", old.name, name, says)
            if up != old.group:
                self._field("groups", id_, "in", old.group, up, self._into(old.name, up))
        for id_ in shown - {one.own for one in self.level.groups.values()}:
            entry = self.data["groups"][id_]
            says = f'The group "{self.was.groups[id_].name}"{self.where} is gone.'
            self.add(("groups", id_), entry, GONE, says)

    def _there(self, table, name, taken, ends=""):
        """The id of something new in the file that the drawing has already: it came with an earlier
        import of the same file, so it isn't new a second time."""
        now = _get(self.whole.target or {}, self.whole.at((*self.path, table)))
        for id_, entry in now.items() if isinstance(now, dict) else ():
            new = id_ not in (self.data.get(table) or {}) and id_ not in self.again
            same = _full(entry).get("name", "" if table == "links" else id_) == name
            if new and same and (not ends or id_.split(" #")[0] == ends):
                self.again.add(id_)
                return id_
        return None

    def _used(self, group):
        """Only a group with something in it was in the file."""
        for part in self.was.parts.values():
            up = part.group
            while up is not None:
                if up == group:
                    return True
                up = self.was.groups[up].group
        return False

    def _into(self, name, group):
        if group is None:
            return f"{name}{self.where} isn't in a group any more."
        new = {self.groups[key]: _name(one) for key, one in self.level.groups.items()}
        return f'{name}{self.where} is in the group "{new.get(group, group)}" now.'

    def _field(self, table, id_, name, old, new, says):
        """One field of an entry. A field that isn't written is GONE."""
        entry = _full(self.data[table][id_])
        self.add((table, id_, name), entry.get(name, GONE), GONE if new is None else new, says)

    def _parts(self):
        taken = self.whole.ids[self.own]["parts"]
        for key, one in self.level.things.items():
            known = one.own in self.was.parts and one.home in (None, self.own)
            known = one.own if known else self._there("parts", _name(one), taken)
            self.parts[key] = known or _id(_name(one), taken, "part")
        for key, one in self.level.things.items():
            id_ = self.parts[key]
            if id_ in self.was.parts:
                self._part(self.was.parts[id_], one)
            elif id_ not in self.again:
                self._new_part(id_, one)
        for id_ in self.was.parts.keys() - set(self.parts.values()):
            says = f"{self.was.parts[id_].name}{self.where} is gone."
            self.add(("parts", id_), self.data["parts"][id_], GONE, says)

    def _part(self, old, one):
        id_, name = old.id, old.name
        fact = (self.about.get("facts") or {}).get(id_)
        was = [text for text in (line(old.name), line(old.kind), line(fact or "")) if text]
        if one.lines != was:
            self._words_of(old, one.lines, was, fact)
        up = self.groups.get(one.group)
        if up != old.group:
            self._field("parts", id_, "in", old.group, up, self._into(name, up))
        holds = self.whole.inner(one.holds, self.own)
        if holds != old.inside:
            says = f"{name}{self.where} holds another drawing now."
            says = f"{name}{self.where} holds no drawing any more." if holds is None else says
            self._field("parts", id_, "inside", old.inside, holds, says)
        if one.facts is not None:
            self._facts("parts", id_, name, old.facts, one.facts)
        fill = (self.about.get("fills") or {}).get(id_)
        if fill and one.fill and one.fill.lower() != fill.lower():
            self.whole.left["new colour"] += 1

    def _words_of(self, old, lines, was, fact):
        """A new name or kind. The line of the fact that every box shows can change too."""
        left = list(lines)
        shown = fact and len(left) > 1 and (left[-1] == line(fact) or len(left) == len(was))
        now = left.pop() if shown else None
        if now and now != line(fact):
            self._one_fact("parts", old.id, old.name, self.was.show, now)
        name, kind = (left[0] if left else ""), line(" ".join(left[1:]))
        if name and name != line(old.name):
            says = f'{old.name}{self.where} is now called "{name}".'
            self._field("parts", old.id, "name", old.name, name, says)
        if kind != line(old.kind):
            says = f'{name or old.name}{self.where} is now "{kind}".'
            says = says if kind else f"{name or old.name}{self.where} has no kind any more."
            self._field("parts", old.id, "kind", old.kind or None, kind or None, says)

    def _new_part(self, id_, one):
        name = _name(one)
        entry = {"name": name}
        moved = one.home is not None and self._from_elsewhere(one)
        if moved:
            entry = {**moved, "name": name}
        elif len(one.lines) > 1:
            entry["kind"] = line(" ".join(one.lines[1:]))[:LONGEST]
        entry.pop("in", None)
        if up := self.groups.get(one.group):
            entry["in"] = up
        if one.mark != "work":
            entry["is"] = one.mark
        if holds := self.whole.inner(one.holds, self.own):
            entry["inside"] = holds
        facts = {_fact_name(key): self._value(text) for key, text in (one.facts or {}).items()}
        if self.was.show and self.was.show not in facts and not moved:
            facts[self.was.show] = []
        if facts:
            entry["facts"] = {**entry.get("facts", {}), **facts}
        self.add(("parts", id_), GONE, entry, f"New{self.where}: {name}.")

    def _from_elsewhere(self, one):
        """The entry of a box that came from another level of this file."""
        base = self.whole.base["inner"].get(one.home, {}) if one.home else self.whole.base
        entry = (base.get("parts") or {}).get(one.own)
        return _full(copy.deepcopy(entry)) if entry is not None else None

    # ---------- facts ----------

    def _facts(self, table, id_, name, old, now, taken=()):
        """The fields of a shape. One that people changed has no proof any more, so they said it."""
        names = fact_names(old, taken)
        for key, fact in names.items():
            was = said(fact, self.whole.says)
            if key not in now:
                says = f'{name}{self.where}: the fact "{fact.name}" is gone.'
                self._fact(table, id_, fact.name, GONE, says)
            elif line(now[key]) != line(was):
                self._one_fact(table, id_, name, fact.name, now[key])
        for key in now.keys() - names.keys() - set(taken):
            self._one_fact(table, id_, name, _fact_name(key), now[key])

    def _one_fact(self, table, id_, name, fact, text):
        value = self._value(text)
        shown = value[0] if value else say("unknown")
        says = f'{name}{self.where}: "{fact}" is now "{shown}".'
        self._fact(table, id_, fact, value, says)

    def _fact(self, table, id_, fact, new, says):
        old = _full(self.data[table][id_]).get("facts") or {}
        self.add((table, id_, "facts", fact), old.get(fact, GONE), new, says)

    def _value(self, text):
        """A fact as it stands there: with the source in it, or else "you said"."""
        words, text = self.whole.says, line(text)
        pattern = re.escape(words.get("from") or "{x} (from: {y})")
        pattern = pattern.replace(r"\{x\}", "(?P<x>.*)").replace(r"\{y\}", "(?P<y>.*)")
        found = re.fullmatch(pattern, text)
        value, source = (found["x"], found["y"]) if found else (text, YOU)
        if not value or value == words.get("unknown", say("unknown")):
            return []
        return [value, self._still(value, source)]

    def _still(self, value, source):
        """The old source counts only for the old value."""
        old = [f for part in self.was.parts.values() for f in part.facts]
        old += [f for link in self.was.links.values() for f in link.facts]
        proved = {(line(f.value), line(f.source)) for f in old if f.value and f.source}
        known = {of for _, of in proved}
        return YOU if source in known and (value, source) not in proved else source

    # ---------- arrows ----------

    def _links(self):
        seen, steps = set(self.level.loose) & set(self.was.links), numbers(self.was)
        kept = set(self.parts.values())
        for key in seen:
            if not {self.was.links[key].start, self.was.links[key].end} <= kept:
                continue  # it goes with its box
            called = self._called(self.was.links[key])
            self.whole.notes.append(
                f"The arrow from {called}{self.where} hangs loose there, so it stays as it was."
            )
        used = self.whole.ids[self.own]["links"]
        for one in self.level.arrows:
            ends = self.parts.get(one.start), self.parts.get(one.end)
            old = self.was.links.get(one.own) if one.own not in seen else None
            if None in ends or ends[0] == ends[1]:
                kind = "arrow to a group" if None in ends else "arrow from a box to itself"
                self.whole.left[kind] += 1
                continue
            if old and (old.start, old.end) == ends:
                seen.add(old.key)
                self._link(old, one, steps.get(old.key, ()))
                continue
            entry, name = self._arrow_entry(old, one, steps)
            if not old and self._there("links", name, used, " > ".join(ends)):
                continue
            key, n = " > ".join(ends), 2
            while key in used:
                key, n = f"{' > '.join(ends)} #{n}", n + 1
            used.add(key)
            names = [_name(self.level.things[id_]) for id_ in (one.start, one.end)]
            says = f"New arrow{self.where}: {names[0]} to {names[1]}{name and f' ({name})'}."
            self.add(("links", key), GONE, entry, says)
        for key in self.was.links.keys() - seen:
            link = self.was.links[key]
            if link.start in kept and link.end in kept:  # or else it goes with its box
                says = f"The arrow from {self._called(link)}{self.where} is gone."
                self.add(("links", key), self.data["links"][key], GONE, says)

    def _called(self, link):
        names = f"{self.was.parts[link.start].name} to {self.was.parts[link.end].name}"
        return f"{names} ({link.name})" if link.name else names

    def _arrow_entry(self, old, one, steps):
        """A new arrow, or an old one that goes to another box now: then it keeps what it says."""
        if not old:  # a copy of an old one still has the numbers of its steps
            name = NUMBERS.sub("", one.label)[:LONGEST]
            return ({"name": name} if name else {}), name
        entry = _full(copy.deepcopy(self.data["links"][old.key]))
        entry.pop("leaves", None), entry.pop("enters", None)
        name = self._name_of(old, one, steps.get(old.key, ()))
        entry["name"] = old.name if name is None else name
        return entry, entry["name"]

    def _name_of(self, old, one, steps):
        """The new name of an arrow, without the numbers before it and after it. None: the same."""
        with speaking(self.was.language):
            was = ": ".join(filter(None, (", ".join(steps), line(old.words))))
            tags, comma = line(listed(old.tags)), words_of(self.was.language)["list"]
        if one.label == line(was):
            return None
        now = NUMBERS.sub("", one.label) if steps else one.label
        if tags and now.endswith(tags):
            now = now[: -len(tags)].rstrip().removesuffix(comma.strip()).rstrip()
        elif tags:
            self.whole.left["changed number on an arrow"] += 1
        now = re.sub("[\u2067-\u2069\u200f]", "", now)
        return None if now == line(old.name) else now[:LONGEST]

    def _link(self, old, one, steps):
        called = self._called(old)
        name = self._name_of(old, one, steps)
        if name is not None:
            says = f'The arrow from {called}{self.where} is now called "{name}".'
            says = says if name else f"The arrow from {called}{self.where} has no name any more."
            self._field("links", old.key, "name", old.name, name or None, says)
        if one.waits is not None and one.waits != old.waits:
            how = "waits now" if one.waits else "doesn't wait any more"
            says = f"The sender of {called}{self.where} {how}."
            self._field("links", old.key, "waits", old.waits, None if one.waits else False, says)
        if one.facts is None:
            return
        fields = dict(one.facts)
        fields.pop("enters", None), fields.pop("leaves", None)
        answer = line(fields.pop("answer", ""))
        if answer != line(old.answer):
            says = f'What comes back on {called}{self.where} is now "{answer}".'
            says = says if answer else f"Nothing comes back on {called}{self.where} any more."
            self._field("links", old.key, "answer", old.answer or None, answer or None, says)
        taken = [key for key in fields if re.fullmatch(r"step_\d+[a-z]?", key)]
        self._facts("links", old.key, called, old.facts, fields, taken)

    # ---------- places, and what can't come back ----------

    def _places(self):
        """Where the boxes are now. When all of them moved the same way, nobody moved a box."""
        (x, y), there = self.about["from"], self.about["places"]
        now = {self.parts[key]: (one.x + x, one.y + y) for key, one in self.level.things.items()}
        shifts = Counter(
            (round(at[0] - there[id_][0]), round(at[1] - there[id_][1]))
            for id_, at in now.items()
            if id_ in there and id_ in self.was.parts
        )
        shift = (0, 0)
        if len(shifts) == 1 and len(there) > 1 and sum(shifts.values()) == len(there):
            [shift] = shifts
        spots = {id_: [_grid(a - shift[0]), _grid(b - shift[1])] for id_, (a, b) in now.items()}
        moved = {id_: at for id_, at in spots.items() if at != _spot(there.get(id_))}
        names = {self.parts[key]: _name(one) for key, one in self.level.things.items()}
        if moved:
            self.whole.places[self.own] = moved, spots, names

    def _other_words(self):
        """The name of the main run can change there. Numbers and reasons can't: they belong
        together, and one alone would be wrong."""
        words, run = self.level.words, next(iter(self.was.runs.values()), None)
        if run and (now := line(words.get("run", ""))) and now != line(run.name):
            self._field("runs", run.id, "name", run.name, now, f'The run is now called "{now}".')
        for id_, part in self.was.parts.items():
            with speaking(self.was.language):
                rows = counts.rows(part)
                was = {
                    "count": [str(part.tally)] if part.tally else [],
                    "why": [n for n, _ in rows if n],
                    "reasons": [text for _, text in rows],
                }
            for kind, lines in was.items():
                if f"{kind}:{id_}" in words and words[f"{kind}:{id_}"].split("\n") != [
                    line(one) for one in lines
                ]:
                    self.whole.left["changed number on a box"] += 1


# ---------- a file from elsewhere ----------


class _New:
    """A new drawing from the levels of a file. Its first level is the big drawing."""

    def __init__(self, found, name, source=None):
        self.found, self.name, self.source, self.left = found, name, source, Counter()
        self.said, self.waiting, self.done = [], [], set()
        self.inner, self.names = {}, {}

    def all(self):
        """The first level with everything that it opens. What is too deep, or what nothing opens,
        is a drawing of its own."""
        levels = {id_: one for id_, one in self.found.levels.items() if one.things}
        if not levels:
            raise DrawingError(["There are no boxes in this file, so there is nothing to draw."])
        opened = {t.holds for one in levels.values() for t in one.things.values()}
        first = next(iter(levels))
        self.waiting = [first, *(id_ for id_ in levels if id_ not in opened and id_ != first)]
        out, taken = Brought(left=self.left, said=self.said), set()
        for n, id_ in enumerate(self.waiting):
            if id_ in self.done:
                continue
            level = levels[id_]
            title = _title(level.title) or (self.name if not n else f"{self.name} {n + 1}")
            self.inner, self.names, self.done = {}, {}, self.done | {id_}
            data = {"format": 1, "title": title, **self.level(level, 0, (id_,))}
            if self.inner:
                data["inner"] = self.inner
            if n:
                out.others[_id(title, taken, "drawing")] = data
                self.said.append(f'"{title}" is a drawing of its own.')
            else:
                out.data = data
        for id_, one in self.found.levels.items():
            if not one.things:
                self.left += one.left
                self.left["empty page"] += id_ not in self.done
        out.left = +self.left
        return out

    def level(self, level, depth, way=()):
        """The data of one level. `way` are the levels around it."""
        self.left += level.left
        taken, groups, parts = set(), {}, {}
        for key, one in level.groups.items():
            groups[key] = _own_id(one, taken, "group")
        for key, one in level.things.items():
            parts[key] = _own_id(one, taken, "part")
        data = {}
        if groups:
            data["groups"] = {
                groups[key]: _entry(_name(one), **{"in": groups.get(one.group)})
                for key, one in level.groups.items()
            }
        data["parts"] = {
            parts[key]: _entry(
                _name(one),
                kind=line(" ".join(one.lines[1:]))[:LONGEST],
                **{"is": one.mark if one.mark != "work" else None, "in": groups.get(one.group)},
                inside=self._inside(one, depth, way),
                facts={_fact_name(k): self._fact(v) for k, v in (one.facts or {}).items()},
            )
            for key, one in level.things.items()
        }
        data["links"] = self._links(level, parts, data["parts"])
        data["places"] = _spread(level, parts, data["parts"])
        return data

    def _fact(self, text):
        text = line(text)[:LONGEST]
        return [text, *([self.source] if self.source else [])] if text != say("unknown") else []

    def _inside(self, one, depth, way):
        """The drawing that a box opens. Two levels are the most, and a way back is no drawing."""
        small = self.found.levels.get(one.holds)
        if small is None or not small.things or one.holds in way:
            return None
        if depth >= DEEPEST:
            if one.holds not in self.waiting:
                self.waiting.append(one.holds)
                self.said.append(
                    f'"{_name(one)}" opens a drawing that is {DEEPEST + 1} levels deep, '
                    f"and {DEEPEST} is the most."
                )
            return None
        if one.holds in self.names:
            return self.names[one.holds]
        id_ = self.names[one.holds] = _id(
            small.title or _name(one), set(self.names.values()), "inside"
        )
        self.done.add(one.holds)
        data = self.level(small, depth + 1, (*way, one.holds))
        self.inner[id_] = {"title": _title(small.title) or _name(one), **data}
        return id_

    def _links(self, level, parts, entries):
        out = {}
        for one in level.arrows:
            start, end = parts.get(one.start), parts.get(one.end)
            if start is None or end is None or start == end:
                kind = "arrow to a group" if start != end else "arrow from a box to itself"
                self.left[kind] += 1
                continue
            key, n = f"{start} > {end}", 2
            while key in out:
                key, n = f"{start} > {end} #{n}", n + 1
            doors = {}
            for name, door, holder in (("leaves", one.leaves, start), ("enters", one.enters, end)):
                small = entries[holder].get("inside") if isinstance(entries[holder], dict) else None
                if door and small:
                    doors[name] = self._door(one, door, small)
            out[key] = _entry(one.label[:LONGEST], **doors)
        return out

    def _door(self, one, door, small):
        """The id of a shape in a level that is done already: the ids are made in the same order."""
        for id_, level in self.found.levels.items():
            if self.names.get(id_) == small and door in level.things:
                taken = set()
                for other in level.groups.values():
                    _own_id(other, taken, "group")
                ids = {key: _own_id(other, taken, "part") for key, other in level.things.items()}
                return ids[door]
        return None


def _spread(level, parts, entries):
    """The places of the boxes on our grid, by their middles, because ours have other sizes."""
    drawing, out = build({"parts": _alone(entries)}), {}
    for key, one in level.things.items():
        w, h = part_size(drawing.parts[parts[key]])
        out[parts[key]] = [_grid(one.x + one.w / 2 - w / 2), _grid(one.y + one.h / 2 - h / 2)]
    left, top = (min(at[n] for at in out.values()) for n in (0, 1))
    return {id_: [x - left, y - top] for id_, (x, y) in out.items()}


def _alone(entries):
    """Parts without what belongs to the rest of the drawing, to measure them."""
    alone = {}
    for id_, one in entries.items():
        one = _full(one)
        alone[id_] = {k: v for k, v in one.items() if k in ("name", "kind", "is")}
    return alone


# ---------- small things ----------


def _entry(name, **more):
    """The short form when there is only a name."""
    more = {key: value for key, value in more.items() if value}
    return {"name": name, **more} if more else name


def _full(entry):
    return {"name": entry} if isinstance(entry, str) else dict(entry or {})


def _name(one):
    return ((one.lines or [""])[0] or say("no_name"))[:LONGEST]


def _title(text):
    """The name of a page, when somebody gave it one."""
    return "" if re.fullmatch(r"\S+-\d+|\W*", text) else text[:LONGEST]


def _grid(value):
    return round(value / UNIT) * UNIT


def _spot(place):
    return [_grid(v) for v in place[:2]] if place else None


def _fact_name(key):
    return line(key.removeprefix("fact_").replace("_", " ")) or key


def _stands(id_):
    """The way to a drawing in the data. The big one has no id."""
    return ("inner", id_) if id_ else ()


def _root(base, target):
    """Where the big drawing of a file stands in the target: it can be a smaller one there, because
    each one can go out alone."""
    if target is None:
        return ()
    ours, alike = _marks(base), {}
    for id_ in ("", *(target.get("inner") or {})):
        there = _marks(_get(target, _stands(id_)))
        alike[id_] = len(ours & there) / len(ours | there)
    best = max(alike, key=alike.get)
    if base["parts"] and not set(base["parts"]) & set(_parts_of(target, best)):
        raise Refused(["This file comes from another drawing: they have no part in common."])
    return _stands(best)


def _marks(data):
    """What tells one drawing from another: its title, and its parts with their names."""
    marks = {("title", data.get("title"))} if isinstance(data, dict) else set()
    for id_, one in _parts_of(data, "").items():
        marks |= {id_, (id_, _full(one).get("name"))}
    return marks


def _parts_of(data, id_):
    parts = _get(data, (*_stands(id_), "parts"))
    return parts if isinstance(parts, dict) else {}


def _ids(*drawings):
    """Every id that is taken in one drawing, here or there: {table: ids}."""
    found = {}
    for table in ("parts", "groups", "links"):
        tables = (_get(data, (table,)) for data in drawings)
        found[table] = {key for one in tables if isinstance(one, dict) for key in one}
    return found


def _id(name, taken, kind):
    """An id from a name: "Mail queue" is "mail-queue". One in other letters gets a number."""
    plain = unicodedata.normalize("NFKD", name.replace("đ", "d").replace("Đ", "D"))
    plain = "".join(c for c in plain if not unicodedata.combining(c)).lower()
    base = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:40].strip("-")
    id_, n = base or f"{kind}-1", 2
    while id_ in taken:
        id_, n = f"{base or kind}-{n}", n + 1
    taken.add(id_)
    return id_


def _own_id(one, taken, kind):
    """The id that a shape had before, when the file has no copy but still says it."""
    if one.own and PART_ID.match(one.own) and one.own not in taken:
        taken.add(one.own)
        return one.own
    return _id(_name(one), taken, kind)


def _get(data, path):
    """The value at a place of the data, or GONE."""
    for step in path:
        data = _full(data) if isinstance(data, str) else data
        if not isinstance(data, dict) or step not in data:
            return GONE
        data = data[step]
    return data


def _dig(patch, path):
    for step in path:
        patch = (patch or {}).get(step)
    return patch


def _put(patch, path, value):
    *way, last = path
    for step in way:
        patch = patch.setdefault(step, {})
    patch[last] = value


def _same(one, two):
    """Short and full forms say the same."""

    def plain(value):
        if value is GONE or value is None:
            return None
        if isinstance(value, dict):
            value = {k: plain(v) for k, v in value.items() if v not in (None, "", {})}
            return value["name"] if set(value) == {"name"} else value
        return value

    return plain(one) == plain(two)


def _missing(data, patch, one):
    """What a difference needs and the drawing has no more: the entry around a field, the ends of an
    arrow, or a group."""
    path, needs, n = one.path, [], 0
    while n < len(path) - 1:
        if path[n] not in ("parts", "links", "groups", "runs", "inner"):
            break
        if n + 2 < len(path):
            needs.append(path[: n + 2])
        n += 2
    around = path[:2] if path[0] == "inner" else ()
    if path[-2:-1] == ("links",) and one.new is not GONE:
        needs += [(*around, "parts", end) for end in path[-1].split(" #")[0].split(" > ")]
    up = one.new.get("in") if isinstance(one.new, dict) else one.new if path[-1] == "in" else None
    if isinstance(up, str):
        needs.append((*around, "groups", up))
    lost = [need for need in needs if _get(data, need) is GONE and not _dig(patch, need)]
    return f'"{lost[0][-1]}"' if lost else ""


def _way(path):
    return " > ".join(map(str, path))


def _ask(one, now):
    here = "it's gone here" if now is GONE else "it was changed here too"
    return (
        f"{one.says} But {here}, so it stays as it is here ({_way(one.path)}). Which one is right?"
    )
