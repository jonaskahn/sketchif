#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Write the skill as one ZIP, for apps that take a skill as an upload.

  package.py [--out dist]

The same files always give the same ZIP.
"""

import argparse
import sys
import zipfile
from pathlib import Path

from validate import NAME, ROOT, shipped, skill_problems

SAME_DATE = (2020, 1, 1, 0, 0, 0)


def pack(skill, folder):
    """Write `folder/sketchif.zip` with the skill folder on top. Returns its path."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{NAME}.zip"
    with zipfile.ZipFile(out, "w") as archive:
        for path in shipped(skill):
            name = f"{NAME}/{path.relative_to(skill).as_posix()}"
            entry = zipfile.ZipInfo(name, SAME_DATE)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes())
    return out


def main(words=None):
    """Pack the skill, but only when nothing is wrong with it."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    asked = parser.parse_args(words)
    skill = ROOT / "skills" / NAME
    found = skill_problems(skill)
    if found:
        print("\n".join(f"Fix: {line}" for line in found), file=sys.stderr)
        return 1
    print(f"Saved {pack(skill, asked.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
