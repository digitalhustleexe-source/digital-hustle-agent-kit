import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gate import assess, changes, git

RULES = dict(allow=["src/*"], review=["src/auth/*"], max_files=2)


class GateTest(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(assess(["src/a", "src/b"], RULES)["decision"], "PASS")

    def test_budget(self):
        self.assertTrue(assess(["src/a", "src/b", "src/c"], RULES)["over_limit"])

    def test_protected(self):
        self.assertEqual(assess(["src/auth/key"], RULES)["decision"], "REVIEW")

    def test_scope(self):
        self.assertEqual(assess(["scope.json"], RULES)["decision"], "REVIEW")

    def test_invalid_budget(self):
        for value in (True, 0, "1", -1):
            with self.assertRaises(ValueError):
                assess([], dict(RULES, max_files=value))

    def test_policy_typo(self):
        with self.assertRaises(ValueError):
            assess([], dict(RULES, reviews=[]))

    def test_real_git(self):
        with tempfile.TemporaryDirectory() as repo, patch.dict(os.environ, GIT_DIR=repo+"/.git",
                                                              GIT_WORK_TREE=repo):
            git("init", "-q")
            root = Path(repo)
            def save():
                git("add", "-A", "--", repo)
                git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "-qm", "fixture")
            (root / "old").touch()
            (root / "deleted").touch()
            save()
            (root / "old").rename(root / "new\nname")
            (root / "deleted").unlink()
            save()
            self.assertCountEqual(changes("HEAD~1", "HEAD")[2],
                                  ["old", "new\nname", "deleted"])
