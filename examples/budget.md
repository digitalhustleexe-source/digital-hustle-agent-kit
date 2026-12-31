# Measure an agent run

Record **one final usage object per response**. For example, after a Responses API call, append only the counters, a unique ID and a stable agent and model label.

```python
import json
from pathlib import Path

def record(response, agent, ledger):
    u = response.usage
    cached = getattr(u.input_tokens_details, "cached_tokens", 0)
    row = dict(id=response.id, agent=agent, model=response.model,
               usage=dict(input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                          input_tokens_details=dict(cached_tokens=cached)))
    with Path(ledger).open("a", encoding="utf8") as f:
        f.write(json.dumps(row) + "\n")
```

Use a single writer or separate files per worker. Keep ledgers private, outside version control. Never log prompts or keys. Copy [budget.json](budget.json), replace the sample model with the exact returned model name, and edit the sample prices. Rates are integers in **US cents per million tokens** for standard input, cached input and output. For example, 200 represents $2 per million. Limits use whole tokens and dollar amounts with at most eight decimal places.

```sh
python3 -I budget.py examples/budget.json examples/usage.jsonl
```

Expected sample result is PASS, 83,000 tokens and $0.259. Cached input is already part of input and reasoning is included in output. Omitted cache details assume zero hits. One ledger defines one budget period. This estimates token charges only. Storage, tools, discounts and subscription quotas are outside its scope.

Run the command between steps in your orchestrator. Only schedule the next step on exit 0. Exit 1 means a cap was exceeded, 2 means invalid data (including an unknown model, duplicate ID or empty file). Equality passes. The check cannot interrupt an in-flight request or prevent concurrent spending.

### Check a report before sharing it

Run this from the repository root to generate a small local report.

```sh
python3 -I budget.py examples/budget.json examples/usage.jsonl > report.json
```

Open `demo/index.html` and choose **Open local report**. Import the JSON summary, not the JSONL ledger. An **INVALID REPORT** message means the lab could not read a consistent summary. Regenerate it from the original ledger. The lab checks counters, cost totals and the decision against the listed overages. It cannot verify prices or limits without the original configuration. Reports can contain private agent names, so review them before sharing.
