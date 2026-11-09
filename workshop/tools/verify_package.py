#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Unpack each ZIP in an empty place and draw with it, the way an app would.

verify_package.py dist/sketchif.zip [dist/sketchif-full.zip]
"""

import argparse
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from validate import NAME, ROOT, skill_problems

EXAMPLE = ROOT / "examples" / "jitsi.json"


def package_problems(package):
    """Everything that is wrong in one ZIP: a list of lines."""
    with tempfile.TemporaryDirectory() as empty:
        place = Path(empty)
        with zipfile.ZipFile(package) as archive:
            archive.extractall(place / "skills")
        on_top = [path.name for path in (place / "skills").iterdir()]
        if on_top != [NAME]:
            return [f"The ZIP must hold one folder, {NAME}, not {', '.join(on_top)}"]
        skill = place / "skills" / NAME
        return skill_problems(skill) + _drawing_problems(skill, place)


def _drawing_problems(skill, place):
    page = place / "page.html"
    asks = [
        ["make", str(EXAMPLE), "-o", str(page)],
        ["check", str(page)],
        *(["export", str(page), form] for form in ("svg", "drawio", "mermaid", "json")),
    ]
    found = []
    for ask in asks:
        ran = subprocess.run(
            [sys.executable, "-B", str(skill / "scripts" / f"{NAME}.py"), *ask],
            capture_output=True,
            text=True,
            cwd=place,
            timeout=60,
        )
        if ran.returncode:
            found.append(f"{' '.join(ask[:1] + ask[2:3])}: {(ran.stderr or ran.stdout).strip()}")
    return found


def main(words=None):
    """Print every problem on its own line."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("packages", type=Path, nargs="+")
    wrong = 0
    for package in parser.parse_args(words).packages:
        found = package_problems(package)
        print("\n".join(f"Fix: {line}" for line in found) or f"{package.name} works on its own.")
        wrong |= bool(found)
    return wrong


if __name__ == "__main__":
    sys.exit(main())
