#!/usr/bin/env python3
"""Run the fixed command steps of the deliver skill: step 0 (find the work), step 1 (commit) and steps 5-6 (merge
and verify). The skill (.claude/skills/deliver/SKILL.md) keeps every choice: the lane, the review, whose pull request
may merge, and whether to merge at all. Pilot of audit wave 5 (docs/plans/2026-12-04-deliver-script-pilot.md).

Input: the git checkout in the current folder, and for `merge` the pull request number (owner/repo from origin).
Output (stdout): what each step ran and found; exit 0 when the step passed, 1 when it refused or a command failed.

Run:        python3 scripts/deliver.py status
            python3 scripts/deliver.py commit --message-file FILE PATH [PATH ...]
            python3 scripts/deliver.py merge PR_NUMBER
Self-test:  python3 scripts/deliver.py --test
Standard library only; needs git and gh on the path.
Prevents: an agent types the same delivery commands by hand in every session (deliver steps 0, 1, 5-6), which costs
  tokens, and a merge without a "Review:" or "Hand steps:" line in the pull request text
Network: github.com through git (fetch of the default branch) and `gh api` (REST: read a pull request, list open
  pull requests, merge one). No other host.
Writes: `commit`: the git index and one commit on the current branch. `merge`: merges one pull request on GitHub with
  a merge commit; updates the remote-tracking default branch. `status`: none.
Credentials: none of its own; git and gh use the credentials already configured.
"""
import argparse
import json
import re
import subprocess
import sys

from check_review_record import has_record  # the same "Review:" test as the pull-request Action (deliver step 3)

DEFAULT_BRANCH = "main"  # the kit's default branch (AGENTS.md "Git history": never push to it directly)
HAND_STEPS_LINE = re.compile(r"(?im)^[ \t>*_-]*hand steps[*_]*:[*_]*[ \t]*\S")  # deliver step 5
ORIGIN_URL = re.compile(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?/?$")


def run(cmd, check=True):
    """Run one command; return its stdout (stripped). With check, a non-zero exit raises RuntimeError."""
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed ({proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def current_branch(runner):
    """The checked-out branch name ("" when HEAD is detached)."""
    return runner(["git", "branch", "--show-current"])


def status(runner, out):
    """Step 0: print the branch, the changed files and the commits that origin does not have. Returns 0."""
    branch = current_branch(runner)
    changed = runner(["git", "status", "--short"])
    ahead = runner(["git", "log", f"origin/{DEFAULT_BRANCH}..HEAD", "--oneline"])  # a failure is FAILED, never "none"
    out(f"branch: {branch or '(detached)'}")
    out("changed files:" + ("\n" + changed if changed else " none"))
    out("commits not on origin/" + DEFAULT_BRANCH + ":" + ("\n" + ahead if ahead else " none"))
    return 0


def commit(runner, out, message_file, paths):
    """Step 1: stage the named paths and commit with the message file. Refuses the default branch and no paths.

    Args:
        runner: the command runner (run, or a fake in the self-test).
        out: the print function.
        message_file: a file that holds the commit message (git commit -F; deliver step 1).
        paths: the files to stage, named one by one (no "git add -A": the agent names the work).
    Returns:
        0 when the commit was made, else 1.
    """
    branch = current_branch(runner)
    if branch in ("", DEFAULT_BRANCH):
        out(f"REFUSED: commit on '{branch or 'detached HEAD'}'; make a branch first (AGENTS.md \"Git history\")")
        return 1
    if not paths:
        out("REFUSED: name the paths to commit")
        return 1
    runner(["git", "add", "--", *paths])
    runner(["git", "commit", "-F", message_file])
    out(runner(["git", "log", "-1", "--oneline"]))
    return 0


def repo_slug(runner):
    """owner/repo of the origin remote on github.com; RuntimeError for another host."""
    found = ORIGIN_URL.search(runner(["git", "remote", "get-url", "origin"]))
    if not found:
        raise RuntimeError("origin is not a github.com repository")
    return f"{found.group(1)}/{found.group(2)}"


def merge_refusal(pr, number):
    """The reason not to merge this pull request, or "" when it may merge.

    Args:
        pr: the pull request as the REST API returns it (a dict).
        number: the pull request number (for the message).
    Returns:
        The reason (text), or "".
    """
    if pr.get("state") != "open" or pr.get("merged"):
        return f"pull request #{number} is not open"
    if (pr.get("base") or {}).get("ref") != DEFAULT_BRANCH:
        return f"pull request #{number} does not target {DEFAULT_BRANCH}"
    body = pr.get("body") or ""
    if not has_record(body):
        return "the pull request text has no filled-in \"Review:\" line (deliver step 3)"
    if not HAND_STEPS_LINE.search(body):
        return "the pull request text has no \"Hand steps:\" line (deliver step 5)"
    return ""


def merge(runner, out, number):
    """Steps 5-6: check the pull request text, list the other open pull requests, merge with a merge commit, verify.

    Args:
        runner: the command runner (run, or a fake in the self-test).
        out: the print function.
        number: the pull request number.
    Returns:
        0 when it merged and the head is on origin/main, else 1.
    """
    slug = repo_slug(runner)
    pr = json.loads(runner(["gh", "api", f"repos/{slug}/pulls/{number}"]))
    reason = merge_refusal(pr, number)
    if reason:
        out(f"REFUSED: {reason}")
        return 1
    others = json.loads(runner(["gh", "api", f"repos/{slug}/pulls?state=open&per_page=100"]))
    for other in others:
        if other.get("number") != number:
            out(f"open: #{other.get('number')} {(other.get('head') or {}).get('ref', '')}")
    head = pr["head"]["sha"]
    result = json.loads(runner(["gh", "api", "-X", "PUT", f"repos/{slug}/pulls/{number}/merge",
                                "-f", "merge_method=merge", "-f", f"sha={head}"]))
    if not result.get("merged"):
        out(f"NOT MERGED: {result.get('message', 'no reason given')}")
        return 1
    out(f"merged #{number} as {result.get('sha', '')[:7]}; checking origin/{DEFAULT_BRANCH}")
    runner(["git", "fetch", "origin", DEFAULT_BRANCH])
    on_main = subprocess_ok(runner, ["git", "merge-base", "--is-ancestor", head, f"origin/{DEFAULT_BRANCH}"])
    out(f"head {head[:7]} on origin/{DEFAULT_BRANCH}: " + ("verified" if on_main else "NOT FOUND"))
    return 0 if on_main else 1


def subprocess_ok(runner, cmd):
    """True when the command exits 0 (a failed command is an answer here, not an error)."""
    try:
        runner(cmd)
        return True
    except RuntimeError:
        return False


def parse(argv):
    """Read the command line.

    Args:
        argv: the arguments after the program name.
    Returns:
        The parsed arguments (step, and the options of that step).
    """
    parser = argparse.ArgumentParser(description="Fixed command steps of the deliver skill (steps 0, 1, 5-6).")
    sub = parser.add_subparsers(dest="step", required=True)
    sub.add_parser("status", help="step 0: find the work")
    com = sub.add_parser("commit", help="step 1: stage the named paths and commit")
    com.add_argument("--message-file", required=True)
    com.add_argument("paths", nargs="+")
    mer = sub.add_parser("merge", help="steps 5-6: merge a pull request with a merge commit and verify")
    mer.add_argument("number", type=int)
    return parser.parse_args(argv)


def main(argv, runner=run, out=print):
    """Run one subcommand.

    Args:
        argv: the arguments after the program name.
        runner: the command runner (run, or a fake in the self-test).
        out: the print function.
    Returns:
        The exit code: 0 when the step passed, 1 when it refused or a command failed.
    """
    args = parse(argv)
    try:
        if args.step == "status":
            return status(runner, out)
        if args.step == "commit":
            return commit(runner, out, args.message_file, args.paths)
        return merge(runner, out, args.number)
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError) as e:  # bad or unexpected JSON from gh
        out(f"FAILED: {e}")
        return 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]:
        import deliver_test  # scripts/deliver_test.py: fake commands, no network, no git writes
        sys.exit(deliver_test.run(sys.modules[__name__]))
    sys.exit(main(sys.argv[1:]))
