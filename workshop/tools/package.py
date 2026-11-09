#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Write the skill as one ZIP, for apps that take a skill as an upload.

  package.py [--out dist]

There is a ZIP for each edition: `sketchif.zip` is core, and `sketchif-full.zip` has the extras too.
The same files always give the same ZIP.
"""

import argparse
import sys
import zipfile
from pathlib import Path

from validate import EDITIONS, NAME, ROOT, edition_of, problems

SAME_DATE = (2020, 1, 1, 0, 0, 0)


def pack(root, folder, edition="core"):
    """Write the ZIP of one edition with the skill folder on top. Returns its path."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{NAME}{'' if edition == 'core' else f'-{edition}'}.zip"
    with zipfile.ZipFile(out, "w") as archive:
        for name, path in edition_of(root, edition).items():
            entry = zipfile.ZipInfo(f"{NAME}/{name}", SAME_DATE)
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
    found = [line for edition in EDITIONS for line in problems(edition_of(ROOT, edition))]
    if found:
        print("\n".join(f"Fix: {line}" for line in found), file=sys.stderr)
        return 1
    for edition in EDITIONS:
        print(f"Saved {pack(ROOT, asked.out, edition)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
