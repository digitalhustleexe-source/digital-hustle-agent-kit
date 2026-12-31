const test = require("node:test");
const assert = require("node:assert/strict");
const {spawnSync} = require("node:child_process");
const {resolve} = require("node:path");
const parse = require("../demo/report.js");

function sample() {
  const result = spawnSync("python3", ["-I", "budget.py", "examples/budget.json", "examples/usage.jsonl"],
    {cwd: resolve(__dirname, ".."), encoding: "utf8"});
  assert.equal(result.status, 0, result.stderr);
  return JSON.parse(result.stdout);
}

test("accepts a real budget.py report with cached tokens", () => {
  const rows = parse(sample());
  assert.equal(rows.length, 3);
  assert.equal(rows[1].usd, "0.16000000");
});

test("accepts team and agent overages independently", () => {
  const r = sample();
  r.decision = "OVER";
  r.team.exceeded = ["tokens"];
  assert.ok(parse(r).every(a => !a.over));
  r.team.exceeded = [];
  r.agents.Builder.exceeded = ["usd"];
  assert.ok(parse(r)[1].over);
});

for (const [label, change] of Object.entries({
  "false pass": r => r.agents.Planner.exceeded.push("tokens"),
  "unexplained OVER": r => r.decision = "OVER",
  "cost off by one unit": r => r.team.usd = "0.25900001",
  "wrong cached total": r => r.team.cached++,
  "invalid cache hits": r => r.agents.Builder.cached = 40000,
  "inconsistent token count": r => r.agents.Builder.input--,
  "unknown reason": r => r.team.exceeded.push("unknown"),
  "nonstring cost": r => r.agents.Reviewer.usd = ["0.05300000"],
  "missing team": r => delete r.team,
  "empty agent map": r => r.agents = {},
})) {
  test("rejects " + label, () => {
    const r = sample();
    change(r);
    assert.throws(() => parse(r));
  });
}
