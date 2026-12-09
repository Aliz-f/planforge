"""Operator-only cleanup of the recorded, fully merged Phase 01 remote refs.

Dry-run by default. Not an agent tool. Never edits local branches, working
files, commits or main. Refuse an altered branch, unknown remote, shallow
history or missing ancestry; use an atomic expected-tip deletion push.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "PHASE_01_BRANCH_HISTORY.tsv"
BASELINE = "79f760f91dd2f8238125bbe097e01e5b3a5928fd"
EXPECTED_REMOTE = re.compile(
    r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)aliz-f/planforge(?:\.git)?/?",
    re.IGNORECASE,
)
SHA = re.compile(r"[0-9a-f]{40}")


class CleanupError(RuntimeError):
    pass


def git(*args):
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), *args],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        raise CleanupError("Git check or operation failed: " + args[0]) from None


def read_manifest(path=MANIFEST):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != ["branch", "pr", "tip", "merge"]:
            raise CleanupError("Invalid history manifest header")
        rows = list(reader)
    names = set()
    for row in rows:
        name = row["branch"]
        if (set(row) != {"branch", "pr", "tip", "merge"}
                or not isinstance(name, str)
                or not re.fullmatch(r"(?:docs|feat|fix|test)/[a-z0-9-]+", name)
                or name in names
                or not re.fullmatch(r"[1-9][0-9]*", row["pr"] or "")
                or not SHA.fullmatch(row["tip"] or "")
                or not SHA.fullmatch(row["merge"] or "")):
            raise CleanupError("Invalid or duplicate history manifest row")
        names.add(name)
    return rows


def remote_heads():
    return {ref.removeprefix("refs/heads/"): sha
            for line in git("ls-remote", "--heads", "origin").splitlines()
            for sha, ref in [line.split("\t", 1)]}


def planned_deletions(rows, refs, verify):
    """Select only exact existing recorded tips; verify all before any push."""
    selected = []
    for row in rows:
        name = row["branch"]
        tip = refs.get(name)
        if tip is None:
            continue  # idempotent if already removed
        if tip != row["tip"]:
            raise CleanupError("Remote branch moved; refusing all deletions: " + name)
        verify(row)
        selected.append(row)
    return selected


def deletion_args(rows):
    # The explicit expected-tip lease is for ref deletion only. No commit
    # rewriting, main push or generic force push is permitted.
    return ["push", "--atomic", *[
        "--force-with-lease=refs/heads/" + row["branch"] + ":" + row["tip"]
        for row in rows
    ], "origin", *[":refs/heads/" + row["branch"] for row in rows]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="Delete only verified remote refs; default previews.")
    args = parser.parse_args(argv)
    try:
        for url in (git("remote", "get-url", "origin"),
                    git("remote", "get-url", "--push", "origin")):
            if not EXPECTED_REMOTE.fullmatch(url):
                raise CleanupError("Origin must be the expected PlanForge GitHub repository")
        if git("rev-parse", "--is-shallow-repository") != "false":
            raise CleanupError("Full history required; fetch an unshallow clone first")
        rows = read_manifest()
        git("fetch", "--prune", "origin")
        refs = remote_heads()
        main_tip = git("rev-parse", "origin/main")
        if refs.get("main") != main_tip:
            raise CleanupError("Remote main changed during verification; rerun")
        git("merge-base", "--is-ancestor", BASELINE, main_tip)

        def verify(row):
            git("merge-base", "--is-ancestor", row["tip"], main_tip)
            git("merge-base", "--is-ancestor", row["merge"], main_tip)
            parents = git("rev-list", "--parents", "-n1", row["merge"]).split()
            if len(parents) != 3 or parents[2] != row["tip"]:
                raise CleanupError("Recorded merge parent mismatch: " + row["branch"])

        selected = planned_deletions(rows, refs, verify)
        for row in selected:
            print(f"{row['branch']}  PR #{row['pr']}  {row['tip']}")
        print(f"{len(selected)} verified remote refs eligible; {len(rows)-len(selected)} already absent.")
        if not args.apply:
            print("Dry run only. Re-run with --apply to delete these exact refs atomically.")
            return 0
        if selected:
            git(*deletion_args(selected))
            remaining = remote_heads()
            if any(row["branch"] in remaining for row in selected):
                raise CleanupError("Remote deletion could not be fully verified")
            git("fetch", "--prune", "origin")
        print(f"Verified removal of {len(selected)} remote refs. Local branches and main untouched.")
        return 0
    except (CleanupError, OSError, ValueError):
        # Fixed Git diagnostics never include authenticated URL or raw stderr.
        error = sys.exc_info()[1]
        print("Cleanup refused: " + (str(error) if isinstance(error,CleanupError)
                                      else "manifest or local Git operation failed"), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
