"""Integration tests against a local throwaway Git repository."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "src"
        self.src.mkdir()
        (self.src / "cart.py").write_text("price = 2\n")
        (self.root / ".gitignore").write_text("tmp/\n")
        self.git("init", "-q")
        self.git("add", ".")
        self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root)

    def commit(self):
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                 "commit", "-qm", "test change")

    def run_gate(self, *args, status=0, policy=HERE / "scope.json"):
        result = subprocess.run(
            [sys.executable, "-I", str(HERE / "gate.py"), "--policy", str(policy),
             "--json", *args],
            cwd=self.src, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        if status == 2:
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr)
            return
        return json.loads(result.stdout)

    def test_demo(self):
        report = self.run_gate("--demo", status=1)
        self.assertEqual(report["files"], 3)
        self.assertEqual(report["findings"][0]["reason"], "protected path")

    def test_clean_worktree(self):
        self.assertEqual(self.run_gate("--worktree")["files"], 0)

    def test_untracked_outside_current_directory(self):
        (self.root / "deploy.sh").touch()
        self.assertEqual(self.run_gate("--staged")["files"], 0)
        data = self.run_gate("--worktree", status=1)
        self.assertEqual(data["findings"][0]["path"], "deploy.sh")

    def test_ignored(self):
        (self.root / "tmp").mkdir()
        (self.root / "tmp" / "artifact").touch()
        self.assertEqual(self.run_gate("--worktree")["files"], 0)

    def test_staged_then_removed_from_disk(self):
        path = self.root / "deploy.sh"
        path.touch()
        self.git("add", "deploy.sh")
        path.unlink()
        for mode in ("--staged", "--worktree"):
            self.assertEqual(self.run_gate(mode, status=1)["files"], 1)

    def test_same_file_counted_once(self):
        path = self.src / "cart.py"
        path.write_text("price = 4\n")
        self.git("add", ".")
        path.write_text("price = 5\n")
        self.assertEqual(self.run_gate("--worktree")["files"], 1)

    def test_changed_policy_cannot_replace_external_rules(self):
        (self.root / "scope.json").write_text('{"allow":["*"],"review":[],"max_files":99}')
        self.git("add", ".")
        self.commit()
        data = self.run_gate("HEAD~1", "HEAD", status=1)
        self.assertEqual(data["findings"], [{"path": "scope.json", "reason": "outside scope"}])

    def test_base_covers_commits_and_edits(self):
        (self.root / "release.txt").touch()
        self.git("add", ".")
        self.commit()
        (self.src / "cart.py").unlink()
        report = self.run_gate("HEAD~1", "--worktree", status=1)
        self.assertEqual(report["files"], 2)

    def test_unknown_revision(self):
        self.run_gate("does-not-exist", status=2)

    def test_duplicate_keys(self):
        path = self.root / "broken.json"
        path.write_text('{"allow": [], "allow": ["*"], "review": [], "max_files": 2}')
        self.run_gate("--worktree", status=2, policy=path)

    def test_conflicting_modes(self):
        self.run_gate("--staged", "--worktree", status=2)
