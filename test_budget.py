import json
import subprocess
import sys
import unittest
from pathlib import Path

from budget import check


class Budget(unittest.TestCase):
    def setUp(self):
        self.rules = json.loads(Path("examples/budget.json").read_text())
        self.events = list(map(json.loads, Path("examples/usage.jsonl").read_text().splitlines()))

    def run_check(self):
        return check(self.rules, self.events)

    def test_cached(self):
        data = self.run_check()["team"]
        self.assertEqual((data["tokens"], data["usd"]), (83000, "0.25900000"))

    def test_boundary(self):
        self.rules["team"] = {"tokens": 83000, "usd": "0.259"}
        self.assertEqual(self.run_check()["decision"], "PASS")

    def test_agent(self):
        self.rules["agents"]["Builder"]["tokens"] = 49999
        self.assertEqual(self.run_check()["decision"], "OVER")

    def test_money(self):
        self.rules["team"]["usd"] = "0.25899999"
        self.assertEqual(self.run_check()["team"]["exceeded"], ["usd"])

    def test_replayed(self):
        self.events.append(self.events[0])
        self.assertRaises(ValueError, self.run_check)

    def test_malformed(self):
        for n in (-1, 1.02, False, 15000):
            self.events[0]["usage"]["input_tokens_details"]["cached_tokens"] = n
            self.assertRaises(ValueError, self.run_check)

    def test_no_leak(self):
        self.events[0]["input"] = "sensitive"
        self.assertNotIn("sensitive", json.dumps(self.run_check()))

    def test_missing(self):
        code = subprocess.call([sys.executable, "budget.py", "examples/budget.json", "absent"],
                               stderr=subprocess.DEVNULL)
        self.assertEqual(code, 2)
