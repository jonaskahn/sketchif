# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from package import pack
from tests.support import ROOT
from validate import repo_problems, skill_problems
from verify_package import package_problems

SKILL = ROOT / "skills" / "sketchif"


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
        self.assertEqual(skill_problems(self.skill), ["SKILL.md never names references/extra.md"])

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
        self.assertEqual(package_problems(pack(SKILL, self.folder)), [])

    def test_the_same_files_give_the_same_zip(self):
        first = pack(SKILL, self.folder / "a").read_bytes()
        self.assertEqual(first, pack(SKILL, self.folder / "b").read_bytes())

    def test_a_missing_module_is_found(self):
        whole, half = pack(SKILL, self.folder), self.folder / "half.zip"
        with zipfile.ZipFile(whole) as old, zipfile.ZipFile(half, "w") as new:
            for name in old.namelist():
                if not name.endswith("route.py"):
                    new.writestr(name, old.read(name))
        self.assertTrue(package_problems(half))
