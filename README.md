![Digital Hustle Agent Kit • Scope checks for coding agents](banner.svg)

# Agent Kit · Scope and budget checks

[**Live demo ↗**](https://digital-hustle-agent-kit.netlify.app/) · [Join the pilot](https://github.com/digitalhustleexe-source/digital-hustle-agent-kit/issues/1) · [Token budgets](examples/budget.md) · [Quick start](#quick-start) · [Codex walkthrough](examples/codex.md) · [GitHub Actions](examples/scope.yml) · [MIT](LICENSE)

You asked a coding agent to fix a shopping cart. Its patch also edits the deployment workflow. **Would you catch that before merging?**

Scope Gate checks changed Git paths against a task's allowed files, review rules and file count limit. Run it before staging, on the index, or between two commits. It works offline with Codex and other coding agents.

**Python 3.10+ · Git 2.31+ · No API key · No third-party packages · No telemetry**

## Track spending across agents

Run `python3 budget.py examples/budget.json examples/usage.jsonl` from the project directory. The included synthetic run has 83,000 tokens across three agents and costs an estimated $0.259 with sample rates. Redirect stdout to a JSON file and open it in the [local budget lab](demo/index.html) by opening demo/index.html after cloning. Use **Simulate spike** to see one agent exceed its limit while the team stays under budget.

The [integration guide](examples/budget.md) covers usage logging, pricing, exit codes and limitations. The checker can stop subsequent steps when your runner respects its exit status. It does not access your subscription or change billing settings.

## Quick start

```sh
git clone https://github.com/digitalhustleexe-source/digital-hustle-agent-kit.git "$HOME/agent-kit"
cd "$HOME/agent-kit"
python3 -I gate.py --demo
```

The sample includes two permitted files and one protected workflow. It deliberately exits with code 1.

```text
REVIEW  /  3 paths  /  limit 8
   protected path '.github/workflows/deploy.yml'
```

## Review your own changes

Start in a clean checkout of the project you want to review. Adapt a copy of [scope.json](scope.json) before the task. Keep the checker and policy outside the agent's write access.

```sh
kit="$HOME/agent-kit"
base=$(git rev-parse --verify HEAD)
# Run the coding task, then review from this same shell.
python3 -I "$kit/gate.py" "$base" --worktree --policy "$kit/scope.json"
```

| Mode | What counts |
|---|---|
| `--worktree` | Union of the index and working tree versus the base, plus new non-ignored files |
| `--staged` | Only the Git index versus the base |
| `BASE HEAD` | Net changes between two snapshots, including deletions |
| `--demo` | Three sample paths. Works outside a Git repo |

Local modes default to HEAD as the base. For a branch review, pass `"$(git merge-base origin/main HEAD)" HEAD`. Add `--json` for machine-readable output with the resolved base, comparison target, counts and findings. For local `--worktree` reviews, add `--provenance` to annotate flagged findings with `change_source` (`staged`, `unstaged`, or `both`). This is opt-in and does not change decisions, exit codes, or default JSON. The label describes where differences occur, not which version is safe. A path staged and subsequently reverted in the working tree is labeled `both`. File names can be sensitive. Review reports before sharing.

| Exit | Decision | Next step |
|---|---|---|
| 0 | PASS | Review the diff and run tests |
| 1 | REVIEW | Inspect flagged paths or split the patch |
| 2 | Error | Check the policy, Git history and arguments |

## Write a policy

```json
{
  "allow": ["src/*", "tests/*", ".github/*"],
  "review": ["src/auth/*", ".github/*", "*/.env*"],
  "max_files": 8
}
```

1. Paths outside **allow** trigger review. An empty list flags every path.
2. **review** flags sensitive paths even inside allowed areas.
3. **max_files** counts distinct paths. A rename counts both endpoints.

Patterns use case-sensitive Python fnmatch syntax on repository-relative paths. A star crosses directories and matches dotfiles. Use exact filenames for narrow tasks.

## Use it in a pull request

Copy [the example](examples/scope.yml) into `.github/workflows/` and place `gate.py` and your policy at the repository root on the base branch. The example reads the checker and policy from the base commit and compares the PR head against its common ancestor. Protect workflow files with reviewer approval. Configure required checks separately to enforce a merge rule.

## Limits

This tool only checks path names. It cannot judge the contents of an allowed file, identify secrets, detect edits fully reverted between snapshots, or inspect nested submodule files. Ignored untracked files are excluded. Use a clean, isolated environment for untrusted projects. The sample policy is illustrative and must be adapted to your repository.

## Contribute

Run `python3 -m unittest -v` on Linux or macOS. Include a small synthetic fixture and expected decision with any rule change. Good first contributions include Windows filename fixtures and a Markdown report renderer. Keep the runtime dependency-free. Never attach credentials or private diffs.

MIT · Independent community project by Digital Hustle.

## First field test

Try one real code change. Run Scope Gate with the policy you intended before you inspect the diff. Did it find something unexpected or flag a harmless edit? [Report one observation](https://github.com/digitalhustleexe-source/digital-hustle-agent-kit/issues/1). A sanitized example is enough. You can also [try the budget lab](https://digital-hustle-agent-kit.netlify.app/) without installing anything.
