# A review loop for Codex

Use an isolated checkout with a clean index. Save a trusted copy of the kit and a task policy outside the writable project. This example assumes a POSIX shell and the kit in `$HOME/agent-kit`.

## 1. Set a budget

Save the following as `$HOME/cart-review.json`. The two exact paths make this a narrower policy than the starter file. Paths are relative to the repository root.

```json
{
  "allow": ["src/cart.py", "tests/test_cart.py"],
  "review": [],
  "max_files": 2
}
```

Record the starting revision in your shell.

```sh
base=$(git rev-parse --verify HEAD)
```

## 2. Give the agent a bounded task

Adapt this prompt to your project.

> Fix rounding of cart totals with decimal prices in src/cart.py. Add a regression test in tests/test_cart.py. Keep the patch to these two files. Run the focused tests and report what changed. If another file needs an edit, ask first. Leave changes uncommitted.

For recurring tasks, adapt this snippet in your project's [AGENTS.md](https://developers.openai.com/codex/guides/agents-md/). Keep the path list specific to each task.

```md
## Change review

- Identify which files the task authorizes before editing.
- Report any need to change deployment, authentication or CI separately.
- Leave the review policy unchanged. Report the test command and outcome.
- If the scope check flags a path, explain why it changed and await review.
```

## 3. Check independently

Run this from your original shell after the agent stops. Quoting the stored base includes commits that the agent may have made during the task.

```sh
python3 -I "$HOME/agent-kit/gate.py" "$base" --worktree --policy "$HOME/cart-review.json"
```

If the report lists a deployment file, inspect it and ask for an explanation before staging anything. Check `git status --short` for new files and `git diff "$base"` for tracked changes. Read the actual patch and test results even on PASS. Once you stage the intended patch, repeat with `--staged` to check exactly what the index contains relative to the base.
