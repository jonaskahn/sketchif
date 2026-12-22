# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Look the facts up in the files that they name.

A source is written like "README.md", "README.md:12" or "deploy/app.yml:12-20". Finding the words
there doesn't make a fact true, and that's why nothing here says "true".
"""

import re
import unicodedata
from dataclasses import dataclass

from .more import facts, table_facts
from .nest import levels

FOUND, ELSEWHERE, NOT_THERE, NO_FILE = "found", "in another line", "not in these words", "no file"
CANNOT = "can't be looked up"
FILE = re.compile(r"^(?P<file>[^:*?\"<>|\n]+?)(?::(?P<first>\d+)(?:-(?P<last>\d+))?)?$")
LARGEST = 2_000_000


@dataclass
class Proof:
    """What the file says about one fact. `line` is where the words are, or None."""

    where: str
    fact: str
    value: str
    source: str
    file: str
    result: str
    line: int | None = None


class Files:
    """The files of one folder. Nothing outside it is ever read."""

    def __init__(self, folder):
        self.folder = folder.resolve()
        self.read = {}

    def lines(self, name):
        """The lines of a file, None when it isn't there, or False when nobody may look."""
        if name not in self.read:
            self.read[name] = self._lines(name)
        return self.read[name]

    def _lines(self, name):
        try:
            path = (self.folder / name).resolve()
            if not path.is_relative_to(self.folder):
                return False
            if not path.is_file():
                return None
            if path.stat().st_size > LARGEST:
                return False
            raw = path.read_bytes()
        except (OSError, ValueError):
            return False
        return False if b"\0" in raw else raw.decode("utf-8", "replace").splitlines()


def look_up(drawing, folder):
    """One Proof for each fact that has a value and a source."""
    files, holders = Files(folder), []
    for one in levels(drawing):
        for part in one.parts.values():
            holders.append((part.name, facts(part)))
        for link in one.links.values():
            ends = f"{one.parts[link.start].name} to {one.parts[link.end].name}"
            holders.append((ends, facts(link)))
        holders += table_facts(one)
    return [
        _proof(where, fact, files)
        for where, own in holders
        for fact in own
        if fact.value is not None and fact.source
    ]


def _proof(where, fact, files):
    def answer(result, file="", line=None):
        return Proof(where, fact.name, fact.value, fact.source, file, result, line)

    named = FILE.match(fact.source.strip())
    lines = files.lines(named["file"]) if named else False
    if lines is None:
        # "you said" and "chat with Mai" are sources too, but nobody can open them.
        looks_like_a_file = named["first"] or re.search(r"\.\w{1,8}$", named["file"])
        return answer(NO_FILE if looks_like_a_file else CANNOT, named["file"])
    if lines is False:
        return answer(CANNOT)
    hits = _hits(fact.value, lines)
    if not hits:
        return answer(NOT_THERE, named["file"])
    if not named["first"]:
        return answer(FOUND, named["file"], hits[0])
    first, last = int(named["first"]), int(named["last"] or named["first"])
    here = next((line for line in hits if first <= line <= last), None)
    if here:
        return answer(FOUND, named["file"], here)
    return answer(ELSEWHERE, named["file"], min(hits, key=lambda line: abs(line - first)))


DAY = re.compile(r"(\d{4})-(\d\d)-(\d\d)$", re.ASCII)
MONTHS = "jan feb mar|mär apr may|mai jun jul aug sep oct|okt nov dec|dez".split()  # noqa: SIM905


def _hits(value, lines):
    """The numbers of the lines that hold the value as whole words, whatever is around it. A file
    may write 6444 as 6,444."""
    said = re.escape(_plain(value))
    if value.isdecimal():
        said = "[,.\u00a0\u202f]?".join(f"{int(value):,}".split(","))
    if day := DAY.match(value):
        said = _day(said, *map(int, day.groups()))
    words = re.compile(rf"(?<!\w){said}(?!\w)")
    return [number for number, line in enumerate(lines, 1) if words.search(_plain(line))]


def _day(said, year, month, day):
    """A date as people write it: 2027-01-11, 11 January 2027, Jan 11, 2027 or 11.01.2027. One like
    01/11/2027 can be two days, so it counts only when the day is over 12."""
    ways = [said, rf"0?{day}\. ?0?{month}\. ?{year}", rf"{year}年0?{month}月0?{day}日"]
    if 0 < month <= 12:
        name = rf"(?:{MONTHS[month - 1]})\w*\.?"
        number = rf"0?{day}(?:st|nd|rd|th|\.)?"
        ways += [rf"{number} {name},? {year}", rf"{name} {number},? {year}"]
        ways.append(rf"0?{day} tháng 0?{month},? (?:năm )?{year}")
    if day > 12:
        ways += [rf"0?{day}/0?{month}/{year}", rf"0?{month}/{day}/{year}"]
    return f"(?:{'|'.join(ways)})"


def _plain(text):
    """Without big letters, extra spaces and the marks of Markdown."""
    text = re.sub(r"(?<!\w)[*_`]+|[*_`]+(?!\w)", "", unicodedata.normalize("NFC", text))
    return " ".join(text.casefold().split())


def seen(drawing, folder):
    """What the page may say about each fact: {source and value: line, or 0 for not there}.

    A page can be drawn far away from the files. Then the old answers stay."""
    old, now = drawing.source.get("checked") or {}, {}
    for proof in look_up(drawing, folder):
        key = f"{proof.source}\n{proof.value}"
        if proof.result not in (NO_FILE, CANNOT):
            now[key] = proof.line or 0
        elif key in old:
            now[key] = old[key]
    return now


def report(proofs):
    """What must be fixed, and what a person should know: (lines, lines)."""
    wrong, know, by = [], [], {}
    for proof in proofs:
        by.setdefault(proof.result, []).append(proof)
    for proof in by.get(NO_FILE, ()):
        wrong.append(f"{proof.where}, {proof.fact}: there is no {proof.file} here.")
    for proof in by.get(ELSEWHERE, ()):
        wrong.append(
            f"{proof.where}, {proof.fact}: {proof.source} doesn't say this, but line {proof.line} "
            "has the words. Read both. The fact is wrong, or its line is."
        )
    for proof in by.get(NOT_THERE, ()):
        know.append(
            f"Look again: {proof.where}, {proof.fact}. {proof.file} doesn't say it in these words."
        )
    know.append(f"Found in the files: {len(by.get(FOUND, ()))} of {len(proofs)} facts.")
    if people := by.get(CANNOT):
        names = ", ".join(dict.fromkeys(proof.source for proof in people))
        know.append(f"Not looked up, because it's no text file in this folder: {names}.")
    return wrong, know
