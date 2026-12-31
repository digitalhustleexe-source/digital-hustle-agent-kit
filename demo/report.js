"use strict";

// Accept the JSON report from budget.py. A report can be checked for internal
// consistency, but only the original policy and ledger can verify actual limits.
function readBudgetReport(data) {
  const valid = condition => {
    if (!condition) throw new Error("Invalid budget report");
  };
  const count = n => Number.isSafeInteger(n) && n >= 0;
  const counters = ["input", "cached", "output", "tokens"];
  function parseRow(row) {
    valid(counters.every(k => count(row[k])));
    valid(row.cached <= row.input && row.tokens === row.input + row.output);
    valid(typeof row.usd === "string" && /^\d{1,32}\.\d{8}$/.test(row.usd));
    valid(Array.isArray(row.exceeded) && new Set(row.exceeded).size === row.exceeded.length);
    valid(row.exceeded.every(key => key === "tokens" || key === "usd"));
    return BigInt(row.usd.replace(".", ""));
  }

  valid(count(data.responses) && data.responses > 0);
  valid(data.agents && typeof data.agents === "object" && !Array.isArray(data.agents));
  const entries = Object.entries(data.agents);
  valid(entries.length > 0 && entries.length <= 100);
  const teamUnits = parseRow(data.team);
  let sum = 0n;
  const rows = entries.map(([name, row]) => {
    valid(name.trim().length > 0);
    const units = parseRow(row);
    sum += units;
    return {name, tokens: row.tokens, usd: row.usd, over: row.exceeded.length > 0};
  });

  for (const key of counters) {
    valid(entries.reduce((total, [, row]) => total + row[key], 0) === data.team[key]);
  }
  valid(sum === teamUnits);
  const over = data.team.exceeded.length > 0 || rows.some(row => row.over);
  valid(data.decision === (over ? "OVER" : "PASS"));
  return rows;
}

if (typeof module !== "undefined") module.exports = readBudgetReport;
