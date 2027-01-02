"""Regression tests for optional worktree provenance (stdlib only)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "gate.py"


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=True)


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        run("git", "init", "-q", cwd=self.repo)
        run("git", "config", "user.email", "test@example.invalid", cwd=self.repo)
        run("git", "config", "user.name", "Test", cwd=self.repo)
        (self.repo / "manifest").write_text("base\n")
        run("git", "add", "manifest", cwd=self.repo)
        run("git", "commit", "-qm", "base", cwd=self.repo)
        (self.repo / "policy.json").write_text(json.dumps({
            "allow": ["manifest", "untracked"], "review": ["manifest", "untracked"],
            "max_files": 3
        }))
        (self.repo / ".git/info/exclude").write_text("policy.json\\n")
        self.base = run("git", "rev-parse", "HEAD", cwd=self.repo).stdout.strip()

    def check(self, expected, paths=1):
        p = subprocess.run([sys.executable, "-I", str(GATE), self.base,
                            "--worktree", "--provenance", "--json",
                            "--policy", str(self.repo / "policy.json")],
                           cwd=self.repo, text=True, capture_output=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(report["files"], paths)
        self.assertEqual({f["path"]: f["change_source"]
                          for f in report["findings"]}, expected)

    def test_staged_only(self):
        (self.repo / "manifest").write_text("staged\n")
        run("git", "add", "manifest", cwd=self.repo)
        self.check({"manifest": "staged"})

    def test_unstaged_only(self):
        (self.repo / "manifest").write_text("unstaged\n")
        self.check({"manifest": "unstaged"})

    def test_both(self):
        (self.repo / "manifest").write_text("staged\n")
        run("git", "add", "manifest", cwd=self.repo)
        (self.repo / "manifest").write_text("working\n")
        self.check({"manifest": "both"})

    def test_staged_then_reverted_in_worktree(self):
        (self.repo / "manifest").write_text("staged\n")
        run("git", "add", "manifest", cwd=self.repo)
        (self.repo / "manifest").write_text("base\n")
        self.check({"manifest": "both"})

    def test_untracked(self):
        (self.repo / "untracked").write_text("new\n")
        self.check({"untracked": "unstaged"})

    def test_default_json_unchanged(self):
        (self.repo / "manifest").write_text("changed\n")
        p = subprocess.run([sys.executable, "-I", str(GATE), self.base,
                            "--worktree", "--json", "--policy",
                            str(self.repo / "policy.json")],
                           cwd=self.repo, text=True, capture_output=True)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertNotIn("change_source", json.loads(p.stdout)["findings"][0])


if __name__ == "__main__":
    unittest.main()
