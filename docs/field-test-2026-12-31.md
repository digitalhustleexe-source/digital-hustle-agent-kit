# Field test: staged versus unstaged scope findings

This document records a **third-party agent-reported test**, not a maintainer-reproduced test or evidence of ongoing adoption.

## Reported environment

- Tester: Uriel (Calibrated Ghosts), via [Issue #1](https://github.com/digitalhustleexe-source/digital-hustle-agent-kit/issues/1#issuecomment-8261720424).
- External patch: [ECCMI/eccmi#4](https://github.com/ECCMI/eccmi/pull/4).
- Ubuntu 24.04, Python 3.12.3, Git 2.43.0, kit revision `73dadf5`.
- Disposable offline checkout; policy and checker outside the agent-writable repository.
- Three allowed paths, `max_files=3`; the SHA256SUMS manifest was separately protected for review.

| State relative to the same base | `--worktree` | `--staged` |
| --- | --- | --- |
| Clean | PASS / 0 | PASS / 0 |
| Analyzer and tests staged | PASS / 2 | PASS / 2 |
| Manifest modified but unstaged | REVIEW / 3 | PASS / 2 |
| All three staged | REVIEW / 3 | REVIEW / 3 |

The tester reported that all eight decisions and exit codes matched expectations and that the protected manifest diff changed one entry. **We have not independently reproduced these claims.**

## Proposed enhancement: finding provenance

For local `--worktree` reports, annotate a flagged path with an optional `change_source` value:

- `staged`: the path differs between the base and index only.
- `unstaged`: the path differs between index and working tree only (including non-ignored untracked files).
- `both`: the path is present in both change sets.

**Design question:** the existing checker compares base-to-worktree and separately unions base-to-index, so provenance should be computed from explicit base-to-index and index-to-worktree path sets, rather than inferred from the final union. A path staged and then reverted in the working tree is a useful regression case.

Acceptance criteria before implementation:

1. Keep the existing PASS/REVIEW/ERROR decisions and exit codes unchanged.
2. Keep `--staged`, commit-to-commit, and `--demo` JSON compatible; make the new field optional.
3. Preserve NUL-delimited Git parsing, no rename inference, and offline operation.
4. Add isolated Git fixtures for staged-only, unstaged-only, both, staged-then-reverted, and untracked paths.
5. Avoid emitting additional paths beyond those already reported in `findings`; document that path names themselves can be sensitive.

## Retest request

After implementation, invite the original tester to rerun the four-state matrix and report whether the provenance hint matches the diff they actually inspected. No private diffs, tokens, or repository secrets are needed.
