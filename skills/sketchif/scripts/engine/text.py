# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""How wide a text will be. Python can't ask the browser, so this errs on the wide side."""

import re
import unicodedata

from .rules import RULES
from .words import FIRST, GOES_ON, LAST, RIGHT, is_rtl, whole

WIDTHS = {
    0.30: "Iijl",
    0.35: " !',.:;`t",
    0.40: "()/[]\\fr|",
    0.50: "-{}",
    0.60: '17J^_aceksvxyz"*',
    0.65: "#$235689?FLZbdghnopqu",
    0.70: "+04<=>EPST~",
    0.80: "&ABCDGHKNOQRUVXY",
    0.90: "mw",
    1.00: "M%",
    1.05: "@W",
}
# Chinese and Japanese have no spaces, so a line can end after nearly every sign. The exceptions are
# the usual ones of Unicode's line breaking (UAX 14): what never begins a line, and never ends one.
# `lines.js` breaks the lines that the page writes itself in the same way.
EAST, CLOSES, OPENS = (RULES["breaks"][name] for name in ("east", "closes", "opens"))
BREAK = re.compile(rf"(?<![{OPENS}])(?:(?<=[{EAST}])(?=.)|(?=[{EAST}]))(?![{CLOSES}])")
FEW = 3  # a line has at least so many signs
SOFT = "\u00ad"  # a hyphen that only shows where a line ends
SLIM = "،؛؟ءآأؤإاةدذرزلهوىي"  # the narrow letters of Arabic
WIDTH_OF = {char: width for width, chars in WIDTHS.items() for char in chars}
# Unicode 16 made these symbols wide. Older Python versions must measure them the same way.
WIDE_SYMBOLS = re.compile(
    "[\u2630-\u2637\u268a-\u268f\u4dc0-\u4dff\U0001d300-\U0001d356\U0001d360-\U0001d376]"
)


def width(text, size):
    """The width of one line in pixels, for common sans-serif fonts in semibold."""
    ems = sum(_em(char) for char in unicodedata.normalize("NFD", text))
    return (
        round(ems, 2) * size
    )  # since Python 3.12 `sum` adds in another way, and nobody should see it


def wrap(text, size, limit):
    """Cut a text into lines that fit the limit. A very long word is cut too, at a soft hyphen
    when it has one."""
    lines, line, cut = [], "", ""
    for word, space in _words(text, size, limit):
        longer = f"{line}{space}{word}".strip()
        if line and width(longer, size) > limit:
            lines.append(line)
            line, cut = word, space
        else:
            line = longer
    if lines and not cut:
        lines[-1], line = _fuller(lines[-1], line, size, limit)
    return _closed([*lines, line] if line else lines or [""], own=whole(text) != text)


def _fuller(before, last, size, limit):
    """One or two signs alone in the last line look lost, like the end of a Japanese verb. So some
    signs of the line before come along."""
    both = before + last
    if len(last) >= FEW:
        return before, last
    ends = (one.start() for one in BREAK.finditer(before) if len(both) - one.start() >= FEW)
    cut = max(ends, default=0)
    if cut < FEW or width(both[cut:], size) > limit:
        return before, last
    return both[:cut], both[cut:]


def _closed(lines, own):
    """Words that go their own way in a sentence can lie in two lines. Each line then has both of
    the invisible signs around them. And a line that begins with such words still belongs to its
    sentence, if the sentence isn't one of its `own` way. So a full stop stays at the right end."""
    out, inside = [], 0
    for line in lines:
        start = FIRST * inside
        inside = max(0, inside + line.count(FIRST) - line.count(LAST))
        line = f"{start}{line}{LAST * inside}"
        out.append(line if own or whole(line) == line else f"{GOES_ON}{line}")
    return out


def _em(char):
    if unicodedata.combining(char) or char in (FIRST, LAST, RIGHT, GOES_ON, SOFT):
        return 0
    if char in WIDTH_OF:
        return WIDTH_OF[char]
    if "\u0600" <= char <= "\u06ff" and is_rtl():
        return 0.50 if char in SLIM else 0.72
    return (
        1.05 if WIDE_SYMBOLS.fullmatch(char) or unicodedata.east_asian_width(char) in "WF" else 0.80
    )


def _ended(piece):
    """The first piece of a word, with a hyphen that people see."""
    return f"{piece.rstrip(f'-{SOFT}')}-"


def _words(text, size, limit):
    """Every piece that stays in one line, and what stands before it: a space or nothing."""
    for chunk in text.split():
        space = " "
        for word in filter(None, BREAK.split(chunk)):
            while width(word, size) > limit:
                softly = (n for n in range(len(word), 0, -1) if word[n - 1] == SOFT)
                if cut := next((n for n in softly if width(_ended(word[:n]), size) <= limit), 0):
                    yield _ended(word[:cut]), space
                else:
                    fits = (n for n in range(len(word), 1, -1) if width(word[:n], size) <= limit)
                    cut = next(fits, 1)
                    yield word[:cut], space
                word, space = word[cut:], " "
            if word:
                yield word, space
            space = ""
