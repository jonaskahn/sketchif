# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from tests.support import ROOT
from validate import skill_problems

# `POWERSHELL=pwsh` tries install.ps1 on macOS and Linux too.
POWERSHELL = os.environ.get("POWERSHELL", "powershell" if os.name == "nt" else "")
KEPT = ("PATH", "SystemRoot", "TEMP", "TMPDIR")


class Installer(unittest.TestCase):
    """The installer of this computer: install.ps1 on Windows, install.sh everywhere else."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        self.project = self.home / "my project"
        self.project.mkdir()

    def install(self, *words, script=ROOT / "install.sh", answer=0, **more):
        if POWERSHELL:
            words = [word.replace("--", "-") for word in words]
            start = [POWERSHELL, "-NoProfile", "-File", str(ROOT / "install.ps1")]
        else:
            start = ["sh", str(script)]
        keep = {key: os.environ[key] for key in KEPT if key in os.environ}
        ran = subprocess.run(
            [*start, *words],
            capture_output=True,
            text=True,
            cwd=self.project,
            env={**keep, "HOME": str(self.home), "USERPROFILE": str(self.home), **more},
            timeout=60,
        )
        said = ran.stdout + ran.stderr
        self.assertEqual(ran.returncode, answer, said)
        # PowerShell breaks long lines anywhere, so the spaces don't count.
        return "".join(said.split())

    def assert_works(self, place):
        skill = place / "sketchif"
        self.assertEqual(skill_problems(skill), [])
        page = self.project / "shop.html"
        command = [sys.executable, "-B", str(skill / "scripts" / "sketchif.py")]
        subprocess.run(
            [*command, "make", str(ROOT / "examples" / "jitsi.json"), "-o", str(page)],
            check=True,
            capture_output=True,
            cwd=self.project,
        )
        self.assertTrue(page.is_file())
        self.assertEqual([p.name for p in place.iterdir()], ["sketchif"])

    def test_it_finds_the_agents(self):
        (self.home / ".claude").mkdir()
        (self.home / ".cursor").mkdir()
        self.install()
        self.assert_works(self.home / ".claude" / "skills")
        self.assert_works(self.home / ".cursor" / "skills")
        self.assertFalse((self.home / ".gemini").exists())

    def test_two_agents_in_one_word(self):
        self.install("--agent", "codex,claude-code")
        self.assert_works(self.home / ".agents" / "skills")
        self.assert_works(self.home / ".claude" / "skills")

    def test_no_agent_means_the_shared_folder(self):
        self.install()
        self.assert_works(self.home / ".config" / "agents" / "skills")

    def test_a_project(self):
        self.install("--target", str(self.project), "--agent", "claude-code")
        self.assert_works(self.project / ".claude" / "skills")
        self.assertFalse((self.home / ".claude").exists())

    def test_an_update_leaves_no_old_files(self):
        place = self.home / ".claude" / "skills"
        self.install("--agent", "claude-code")
        (place / "sketchif" / "references" / "old.md").write_text("old")
        self.install("--agent", "claude-code")
        self.assert_works(place)

    def test_a_folder_of_somebody_else_stays(self):
        other = self.home / ".claude" / "skills" / "sketchif"
        other.mkdir(parents=True)
        (other / "mine.txt").write_text("keep me")
        said = self.install("--agent", "claude-code", answer=1)
        self.assertIn("soitstaysasitis", said)
        self.assertEqual([p.name for p in other.iterdir()], ["mine.txt"])

    def test_wrong_words_change_nothing(self):
        self.assertIn("noagentnobody", self.install("--agent", "nobody", answer=1))
        self.install("--branch", "../../other", answer=1)
        self.assertEqual(list(self.home.rglob("sketchif")), [])

    @unittest.skipIf(POWERSHELL, "only install.sh takes another address")
    def test_a_download(self):
        archive, alone = self.home / "repo.tar.gz", self.home / "install.sh"
        with tarfile.open(archive, "w:gz") as out:
            out.add(ROOT / "skills", "sketchif-main/skills")
        shutil.copy(ROOT / "install.sh", alone)
        self.install("--agent", "codex", script=alone, SKETCHIF_URL=archive.as_uri())
        self.assert_works(self.home / ".agents" / "skills")

    @unittest.skipIf(POWERSHELL, "only install.sh takes another address")
    def test_a_failed_download_keeps_the_old_skill(self):
        self.install("--agent", "codex")
        alone = shutil.copy(ROOT / "install.sh", self.home / "install.sh")
        self.install(
            "--agent", "codex", script=alone, answer=1, SKETCHIF_URL="file:///nothing/here"
        )
        self.assert_works(self.home / ".agents" / "skills")
