# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""What people read in a drawing and on its page, in the language of the drawing.

The English words stand in `assets/words.js`, and each other language has the same keys in a file
like `words-vi.js`. What draws something speaks the language of the drawing. All the rest is for the
agent and stays English. The end of `words.js` does the same on the page, and `language.test.js`
compares both.
"""

import re
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache, wraps

from .rules import FILE, RULES, plain_json

ENGLISH = "en"
FILES = {ENGLISH: FILE.with_name("words.js")}
FILES |= {path.stem[6:]: path for path in sorted(FILE.parent.glob("words-*.js"))}
WORDS = plain_json(FILES[ENGLISH])
ONE_FORM = ("ja", "vi")  # languages in which a word never changes after a number
# Invisible signs around words that go their own way: FIRST lets their first letter say which way,
# and RIGHT says it. A line that begins with GOES_ON belongs to a sentence from right to left.
# LETTER is one that goes from left to right.
RIGHT, FIRST, LAST, GOES_ON = "\u2067", "\u2068", "\u2069", "\u200f"
LETTER = re.compile(r"[^\W\d_\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufefc]")
STRONG = re.compile(r"[^\W\d_]")
PLAIN_NUMBER = re.compile(r"\d+([.,]\d+)*")

_language = ContextVar("language", default=ENGLISH)


@contextmanager
def speaking(language):
    """Everything in here says its words in this language."""
    before = _language.set(language)
    try:
        yield
    finally:
        _language.reset(before)


def in_its_words(draw):
    """For a function that takes a drawing first: it speaks the language of that drawing."""

    @wraps(draw)
    def speak(drawing, *more, **named):
        with speaking(drawing.language):
            return draw(drawing, *more, **named)

    return speak


def language():
    """The language that is spoken now."""
    return _language.get()


def words_of(name):
    """All words of a language. What it doesn't have yet is English."""
    return _all(name)


@cache
def _all(name):
    own = {} if name == ENGLISH else plain_json(FILES[name])
    return {**RULES["says"], **WORDS, **own}


def spoken():
    """What a picture says about its language, so that a browser takes the right letters and a
    screen reader the right voice. English says nothing."""
    if language() == ENGLISH:
        return ""
    way = 'direction="ltr" ' if is_rtl() else ""  # `mirror.py` says why
    return f'lang="{language()}" xml:lang="{language()}" {way}'


def is_rtl():
    """True when this language goes from right to left."""
    return words_of(language())["direction"] == "rtl"


def say(key, **values):
    """The words for a key, with the values in their places, as `say` does on the page. Words that
    change with a number have a form for each kind of number, and `n` chooses."""
    words = words_of(language())[key]
    if isinstance(words, dict):
        words = words.get(plural(values["n"]), words["other"])
    return re.sub(r"\{(\w+)\}", lambda m: _value(values.get(m[1], "")), words)


def called(kind, name):
    """The word for a name in the data, like a field. A name that has no word stays as it is."""
    key = f"{kind}_{name}"
    return say(key) if key in words_of(language()) else name


def _value(value):
    if isinstance(value, float):
        return f"{value:.10g}".replace(".", words_of(language())["decimal"])
    return apart(str(value))


def plural(number):
    """The form that a number asks for, by the plural rules of Unicode's CLDR."""
    if language() in ONE_FORM:
        return "other"
    number = float(number)
    if number != int(number):
        return "other"
    if language() != "ar":
        return "one" if number == 1 else "other"
    if number < 3:
        return ("zero", "one", "two")[int(number)]
    rest = number % 100
    return "few" if 3 <= rest <= 10 else "many" if rest > 10 else "other"


def grouped(number):
    """A big number as people write it, like 6,444 or 6.444."""
    own = words_of(language())
    signs = {",": own["thousands"], ".": own["decimal"]}
    return re.sub(r"[,.]", lambda m: signs[m[0]], f"{number:,}")


def listed(items, long=False):
    """Some things behind each other. `long` ones have commas inside."""
    return words_of(language())["long_list" if long else "list"].join(apart(str(i)) for i in items)


def sentences(items):
    """Some sentences behind each other. Japanese has no space between them."""
    return words_of(language())["between"].join(filter(None, items))


def small(name):
    """A name in the middle of a sentence. Only English and Vietnamese write it small there."""
    return name.lower() if language() in (ENGLISH, "vi") else name


def capital(text):
    """The same text at the start of a sentence."""
    return text[:1].upper() + text[1:]


def apart(value):
    """A value inside a sentence from right to left. When it goes the other way, two invisible signs
    keep it in order, and the rest of the sentence too."""
    if not is_rtl() or not value:
        return value
    mixed = LETTER.search(value) or (
        re.search(r"\d", value) and not PLAIN_NUMBER.fullmatch(value.strip())
    )
    return f"{FIRST}{value}{LAST}" if mixed else value


def whole(text):
    """The same for a text that stands alone, like the name of a box: "C++" keeps its plus signs at
    the end."""
    if not is_rtl() or FIRST in text or GOES_ON in text or re.fullmatch(r"\w*", text):
        return text
    first = STRONG.search(text)
    if first and not LETTER.match(first[0]):
        return text
    return f"{FIRST}{text}{LAST}" if first or re.search(r"\d", text) else text
