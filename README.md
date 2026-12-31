![Digital Hustle Agent Kit • Scope checks for coding agents](banner.svg)

# Agent Kit · Scope Gate

[Quick start](#quick-start) · [Codex walkthrough](examples/codex.md) · [GitHub Actions](examples/scope.yml) · [MIT](LICENSE)

You asked a coding agent to fix a shopping cart. Its patch also edits the deployment workflow. **Would you catch that before merging?**

Scope Gate checks changed Git paths against a task's allowed files, review rules and file count limit. Run it before staging, on the index, or between two commits. It works offline with Codex and other coding agents.

**Python 3.10+ · Git 2.31+ · No API key · No third-party packages · No telemetry**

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

Local modes default to HEAD as the base. For a branch review, pass `"$(git merge-base origin/main HEAD)" HEAD`. Add `--json` for machine-readable output with the resolved base, comparison target, counts and findings. File names can be sensitive. Review reports before sharing.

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
