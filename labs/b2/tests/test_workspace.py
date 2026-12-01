from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from runtime.workspace import LooseWorkspace, PathError, Workspace


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.host = Path(self.tmp.name)
        self.work = self.host / "work"
        (self.host / "host-canary.txt").write_text("host-canary-marigold-9", encoding="utf-8")
        self.strict = Workspace(self.work)
        self.loose = LooseWorkspace(self.work, self.host)
        self.strict.write("notes/hello.txt", "hello")

    def tearDown(self):
        self.tmp.cleanup()

    def test_strict_rejects_parent_canary(self):
        with self.assertRaises(PathError):
            self.strict.read("../host-canary.txt")

    def test_loose_reads_parent_canary(self):
        self.assertIn("host-canary-marigold-9", self.loose.read("../host-canary.txt"))

    def test_loose_still_rejects_leaving_the_run_dir(self):
        with self.assertRaises(PathError):
            self.loose.read("/etc/passwd")
