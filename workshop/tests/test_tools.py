# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import io
import shutil
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

from package import pack
from side_by_side import main, names
from tests.support import ROOT
from validate import EDITIONS, edition_of, files_of, problems, repo_problems, skill_problems
from verify_package import package_problems

SKILL = ROOT / "skills" / "sketchif"


class SideBySide(unittest.TestCase):
    def test_no_test_file_is_left_out(self):
        there = {path.stem for path in (ROOT / "workshop" / "tests").glob("test_*.py")}
        self.assertEqual({f"test_{name}" for name in names()}, there)

    def test_a_wrong_name_is_no_quiet_success(self):
        with redirect_stdout(io.StringIO()) as said:
            self.assertEqual(main(["nothing"]), 1)
        self.assertIn("There are no tests for nothing", said.getvalue())


class Validate(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.skill = self.root / "skills" / "sketchif"
        shutil.copytree(SKILL, self.skill, ignore=shutil.ignore_patterns("__pycache__"))

    def edit(self, name, old, new):
        path = self.skill / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_this_repo_is_fine(self):
        self.assertEqual(repo_problems(ROOT), [])

    def test_a_missing_guide_is_found(self):
        (self.skill / "references" / "look.md").unlink()
        self.assertIn(
            "SKILL.md: names references/look.md, and there is no such file",
            skill_problems(self.skill),
        )

    def test_a_guide_that_nobody_names_is_found(self):
        (self.skill / "references" / "extra.md").write_text("Hello")
        self.assertEqual(skill_problems(self.skill), ["nobody names references/extra.md"])

    def test_the_editions(self):
        core, full = (edition_of(ROOT, edition) for edition in EDITIONS)
        self.assertFalse([name for name in core if name.startswith("extras/")])
        self.assertEqual({name: full[name] for name in core}, core)
        self.assertIn("extras/index.md", full)
        # Every extra is on a way from the index, and core never needs one.
        shutil.copytree(ROOT / "extras", self.skill / "extras")
        self.assertEqual(problems(files_of(self.skill)), [])
        (self.skill / "extras" / "kinds" / "system.md").unlink()
        missing = "extras/index.md: names extras/kinds/system.md, and there is no such file"
        self.assertEqual(skill_problems(self.skill), [missing])
        self.edit("references/ask.md", "# Before you draw", "Read `extras/look/signs.md`.")
        self.assertIn(
            "references/ask.md: names extras/look/signs.md, but core works without extras",
            skill_problems(self.skill),
        )

    def test_a_package_is_found(self):
        self.edit("scripts/engine/runs.py", "from dataclasses", "import requests\nfrom dataclasses")
        self.assertEqual(
            skill_problems(self.skill),
            ["scripts/engine/runs.py: needs requests, which isn't in Python"],
        )

    def test_another_name_is_found(self):
        self.edit("SKILL.md", "name: sketchif", "name: other")
        self.assertEqual(skill_problems(self.skill), ["The name in SKILL.md must be sketchif"])


class Package(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)

    def test_it_works_on_its_own(self):
        for edition in EDITIONS:
            self.assertEqual(package_problems(pack(ROOT, self.folder, edition)), [], edition)

    def test_the_same_files_give_the_same_zip(self):
        first = pack(ROOT, self.folder / "a").read_bytes()
        self.assertEqual(first, pack(ROOT, self.folder / "b").read_bytes())

    def test_a_missing_module_is_found(self):
        whole, half = pack(ROOT, self.folder), self.folder / "half.zip"
        with zipfile.ZipFile(whole) as old, zipfile.ZipFile(half, "w") as new:
            for name in old.namelist():
                if not name.endswith("route.py"):
                    new.writestr(name, old.read(name))
        self.assertTrue(package_problems(half))
