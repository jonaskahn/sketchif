#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Write the version of each style and script file into the links of every page.

A browser keeps old files for a while. New HTML with an old stylesheet looks broken, so each link ends with
a mark that comes from the content of its file: a new file has a new address. Run it after a change in assets/css or
assets/js. `stamp.py --check` changes nothing and says which page is old.
"""

import re
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent
LINK = re.compile(r'((?:href|src)=")((?:\.\./)*assets/(?:css|js)/[\w.-]+)(?:\?v=\w*)?"')


def stamped(page):
    """The text of a page with the right marks."""

    def one(link):
        file = (page.parent / link[2]).resolve()
        return f'{link[1]}{link[2]}?v={sha256(file.read_bytes()).hexdigest()[:8]}"'

    return LINK.sub(one, page.read_text(encoding="utf-8"))


def main():
    pages = [*ROOT.glob("*.html"), *ROOT.glob("docs/*.html")]
    old = [page for page in sorted(pages) if stamped(page) != page.read_text(encoding="utf-8")]
    for page in old:
        print(page.relative_to(ROOT).as_posix())
        if "--check" not in sys.argv:
            page.write_text(stamped(page), encoding="utf-8")
    return 1 if old and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
