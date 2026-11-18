#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Run every test file in a process of its own, as many at a time as there are processors.

  side_by_side.py           all Python tests
  side_by_side.py text nest only these, without `test_`

It prints the whole answer of a file that fails, and one line for all the others. It ends with 0
when all is well and 1 when something failed.
"""

import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

WORKSHOP = Path(__file__).resolve().parents[1]
# The slow ones go first, so that none of them waits for the end.
SLOW = ("drawing", "installers", "command", "looks", "place", "compare", "tools")


def names():
    """The test files without `test_`, the slow ones in front."""
    found = sorted(path.stem[5:] for path in (WORKSHOP / "tests").glob("test_*.py"))
    return sorted(found, key=lambda name: SLOW.index(name) if name in SLOW else len(SLOW))


def run(name):
    """One file: (name, did it pass, its answer)."""
    words = [sys.executable, "-m", "unittest", f"tests.test_{name}"]
    done = subprocess.run(words, cwd=WORKSHOP, capture_output=True, text=True, encoding="utf-8")
    return name, done.returncode == 0, done.stdout + done.stderr


def main(words=None):
    """Run the files that somebody names, or all of them."""
    known, start = names(), time.monotonic()
    asked = (sys.argv[1:] if words is None else words) or known
    if strange := [name for name in asked if name not in known]:
        print(f"There are no tests for {', '.join(strange)}. There are: {', '.join(known)}.")
        return 1
    failed, count = [], 0
    with ThreadPoolExecutor(os.cpu_count() or 1) as pool:
        for one in as_completed([pool.submit(run, name) for name in asked]):
            name, passed, answer = one.result()
            count += int(found[1]) if (found := re.search(r"^Ran (\d+) test", answer, re.M)) else 0
            if not passed:
                failed.append(name)
                print(f"===== {name}\n{answer}")
    took = f"{count} tests in {len(asked)} files, {time.monotonic() - start:.0f} s"
    print(f"Failed: {', '.join(sorted(failed))}. {took}." if failed else f"All passed. {took}.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
