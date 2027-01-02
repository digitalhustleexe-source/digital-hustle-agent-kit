"""Review the paths changed by a coding task, locally and in CI."""
import argparse
import json
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate policy key {key!r}")
        result[key] = value
    return result


def validate(policy):
    if not isinstance(policy, dict) or set(policy) != {"allow", "review", "max_files"}:
        raise ValueError("expected allow, review and max_files")
    for key in ("allow", "review"):
        patterns = policy[key]
        if not isinstance(patterns, list) or not all(
            isinstance(p, str) and p.strip() for p in patterns
        ):
            raise ValueError(f"{key} must be an array of nonempty glob strings")
    if type(policy["max_files"]) is not int or policy["max_files"] < 1:
        raise ValueError("max_files must be a positive integer")


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)


def resolve(ref):
    return git("rev-parse", "--verify", "--end-of-options",
               ref + "^{commit}").decode("ascii").strip()


def names(raw):
    return {p.decode("utf8", "surrogateescape") for p in raw.split(b"\0") if p}


def changes(base, head=None, *, worktree=False, staged=False):
    """Return repository-relative paths. Never parse Git's human-readable quoting."""
    start = resolve(base)
    if worktree or staged:
        end = "WORKTREE" if worktree else "INDEX"
        args = [] if worktree else ["--cached"]
    else:
        end = resolve(head or "HEAD")
        args = [end]

    def diff_paths(*extra):
        return names(git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                         "--ignore-submodules=none", "--no-relative", "--name-only",
                         "-z", start, *extra, "--"))

    paths = diff_paths(*args)
    if worktree:
        # Git diff omits new files until they enter the index. Run at the
        # repository root to include files outside the current subdirectory.
        root = git("rev-parse", "--show-toplevel").removesuffix(b"\n")
        paths.update(names(git("-C", root.decode("utf8", "surrogateescape"),
                               "ls-files", "--others", "--exclude-standard", "-z")))
        # A staged edit may have been undone in the working copy only.
        paths.update(diff_paths("--cached"))
    return start, end, sorted(paths)


def change_sources(base):
    """Classify changes in the index and working tree."""
    start = resolve(base)
    flags = ("--no-ext-diff", "--no-textconv", "--no-renames",
             "--ignore-submodules=none", "--no-relative", "--name-only", "-z")
    staged = names(git("diff", *flags, "--cached", start, "--"))
    unstaged = names(git("diff", *flags, "--"))
    root = git("rev-parse", "--show-toplevel").rstrip(b"\n")
    unstaged.update(names(git("-C", root.decode("utf8", "surrogateescape"),
                              "ls-files", "--others", "--exclude-standard", "-z")))
    return {path: ("both" if path in staged and path in unstaged else
                   "staged" if path in staged else "unstaged")
            for path in staged | unstaged}


def assess(paths, policy, sources=None):
    validate(policy)
    paths = sorted(set(paths))
    findings = []
    for path in paths:
        if not any(fnmatchcase(path, p) for p in policy["allow"]):
            reason = "outside scope"
        elif any(fnmatchcase(path, p) for p in policy["review"]):
            reason = "protected path"
        else:
            continue
        finding = dict(path=path, reason=reason)
        if sources is not None and path in sources:
            finding["change_source"] = sources[path]
        findings.append(finding)
    over = len(paths) > policy["max_files"]
    return dict(decision="REVIEW" if findings or over else "PASS",
                files=len(paths), limit=policy["max_files"], over_limit=over,
                findings=findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", nargs="?", help="starting commit or tag")
    parser.add_argument("head", nargs="?", help="ending commit (default HEAD)")
    parser.add_argument("--policy", type=Path, default=Path("scope.json"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="evaluate sample paths")
    mode.add_argument("--worktree", action="store_true", help="include local edits and new files")
    mode.add_argument("--staged", action="store_true", help="compare against the Git index")
    parser.add_argument("--json", action="store_true", help="write JSON to stdout")
    parser.add_argument("--provenance", action="store_true",
                        help="annotate worktree findings with staged/unstaged origin")
    args = parser.parse_args()
    if args.provenance and not args.worktree:
        parser.error("--provenance requires --worktree")
    if args.demo and args.base:
        parser.error("--demo does not accept revisions")
    if (args.staged or args.worktree) and args.head:
        parser.error("local mode accepts only the base revision")
    if not (args.demo or args.base or args.staged or args.worktree):
        parser.error("provide a base commit, --worktree, --staged or --demo")
    try:
        policy = json.loads(args.policy.read_text(encoding="utf8"), object_pairs_hook=unique_keys)
        validate(policy)
        if args.demo:
            base, head = "sample", "sample"
            paths = ["src/cart.py", "tests/test_cart.py", ".github/workflows/deploy.yml"]
        else:
            base, head, paths = changes(args.base or "HEAD", args.head,
                                        worktree=args.worktree, staged=args.staged)
        sources = change_sources(args.base or "HEAD") if args.provenance else None
        report = dict(base=base, head=head, **assess(paths, policy, sources))
    except subprocess.CalledProcessError:
        print("Cannot evaluate change. Check the Git repository and revisions.", file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError) as exc:
        print("Cannot evaluate change:", ascii(str(exc)), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{report['decision']}  /  {report['files']} paths  /  limit {report['limit']}")
        if report["over_limit"]:
            print("  File budget exceeded")
        for item in report["findings"]:
            print("  ", item["reason"], ascii(item["path"]),
                  f"[{item['change_source']}]" if "change_source" in item else "")
    return int(report["decision"] == "REVIEW")


if __name__ == "__main__":
    sys.exit(main())
