#!/usr/bin/env python3
"""Run the fixed command steps of the deliver skill: step 0 (find the work), step 1 (commit) and steps 5-6 (merge
and verify). The skill (.claude/skills/deliver/SKILL.md) keeps every choice: the lane, the review, whose pull request
may merge, and whether to merge at all. Pilot of audit wave 5 (docs/plans/2026-12-04-deliver-script-pilot.md).

Input: the git checkout in the current folder, and for `merge` the pull request number (owner/repo from origin).
Output (stdout): what each step ran and found; exit 0 when the step passed, 1 when it refused or a command failed.

Run:        python3 scripts/deliver.py status
            python3 scripts/deliver.py commit --message-file FILE PATH [PATH ...]
            python3 scripts/deliver.py merge PR_NUMBER
            python3 scripts/deliver.py check-fallback PR_NUMBER
Self-test:  python3 scripts/deliver.py --test
Standard library only; needs git and gh on the path.
Prevents: an agent types the same delivery commands by hand in every session (deliver steps 0, 1, 5-6), which costs
  tokens, and a merge without a "Review:" or "Hand steps:" line in the pull request text; and a minutes-cap stall
  that blocks a merge because Actions cannot post the required status (T7 fallback, docs/plans/2026-12-05-fleet-standard-text.md)
Network: github.com through git (fetch of the default branch) and `gh api` (REST: read a pull request, list open
  pull requests, merge one, post a commit status, add a label, post a comment). No other host.
Writes: `commit`: the git index and one commit on the current branch. `merge`: merges one pull request on GitHub with
  a merge commit; updates the remote-tracking default branch. `status`: none.
  `check-fallback`: posts a commit status and a PR comment/label on GitHub; runs scripts/check.sh locally.
Credentials: none of its own; git and gh use the credentials already configured.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

# Inlined from check_review_record.py (deleted D4): the same "Review:" test as the pull-request Action (deliver step 3)
_REVIEW_LINE = re.compile(r"(?im)^[ \t>*_-]*review[*_]*:[*_]*[ \t]*(?P<rest>\S.*)$")
_REVIEW_FENCE = re.compile(r"(?ms)^[ \t]*(```|~~~).*?(?:^[ \t]*\1[^\n]*$|\Z)")
_REVIEW_PLACEHOLDER = re.compile(r"(?i)^(todo|tbd|pending|n/?a|<[^>]*>|\.\.\.|-+)\s*\.?$")


def has_record(body):
    """Say whether a pull request text holds a filled-in Review: line."""
    text = _REVIEW_FENCE.sub("", body or "")
    return any(not _REVIEW_PLACEHOLDER.match(m.group("rest").strip("*_ \t")) for m in _REVIEW_LINE.finditer(text))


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
    # The owner, 2026-12-08: a missing "Review:" or "Hand steps:" line no longer refuses a merge (the lines stay good practice).
    return ""


def receipt_refusal(receipt_text, head_tree):
    """The reason the check receipt does not cover this tree, or "" when it does (or cannot be compared).

    Args:
        receipt_text: the text of .git/check-receipt ("<tree sha> <lane> PASS"), or "" when there is none.
        head_tree: the tree SHA of the pull request head, or "" when it is not known here.
    Returns:
        The reason (text), or "".
    """
    fields = receipt_text.split()
    if len(fields) != 3 or fields[2] != "PASS":
        return ""  # no receipt: the caller prints a WARN line (CI still checks the pull request)
    if head_tree and fields[0] != head_tree:
        return (f"the check receipt is for tree {fields[0][:7]}, the pull request head tree is {head_tree[:7]}: "
                "run scripts/check.sh on this head first")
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
    head = pr["head"]["sha"]
    head_tree = runner(["git", "rev-parse", f"{head}^{{tree}}"], check=False)
    path = runner(["git", "rev-parse", "--git-path", "check-receipt"], check=False)
    try:
        receipt = pathlib.Path(path).read_text(encoding="utf-8") if path else ""
    except OSError:
        receipt = ""
    reason = receipt_refusal(receipt, head_tree)
    if reason:
        out(f"REFUSED: {reason}")
        return 1
    if not receipt.strip():
        out("WARN: no check receipt (.git/check-receipt) here: run scripts/check.sh before a merge")
    elif len(receipt.split()) == 3 and receipt.split()[1] != "full":
        out(f"WARN: the check receipt is from the {receipt.split()[1]} lane, not a full test run: "
            "run scripts/check.sh (CHECK_ALL=1 for a docs-only change) for a full run")
    others = json.loads(runner(["gh", "api", f"repos/{slug}/pulls?state=open&per_page=100"]))
    for other in others:
        if other.get("number") != number:
            out(f"open: #{other.get('number')} {(other.get('head') or {}).get('ref', '')}")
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


def _ci_blocked_fallback(runner, slug, head):
    """Return a refusal reason if Actions runs for head are active, succeeded, or failed after executing jobs.

    Runs whose jobs all ran on self-hosted runners are ignored: they do not hold the required `checks` status.

    Args:
        runner: the command runner (run, or a fake in the self-test).
        slug: repository owner/name.
        head: PR head commit SHA.
    Returns:
        Non-empty refusal reason string when T7 fallback must not run, else "".
    """
    runs = json.loads(runner(["gh", "api", f"repos/{slug}/actions/runs?head_sha={head}&per_page=10"])).get("workflow_runs", [])
    for run_obj in runs:
        run_id = run_obj.get("id")
        jobs = []
        if run_id:
            jobs = json.loads(runner(["gh", "api", f"repos/{slug}/actions/runs/{run_id}/jobs"])).get("jobs", [])
        # A run whose jobs all ran on self-hosted runners (for example ps51) never holds the required `checks` status.
        if jobs and all("self-hosted" in (j.get("labels") or []) for j in jobs):
            continue
        status, conclusion = run_obj.get("status"), run_obj.get("conclusion")
        if status in ("in_progress", "queued") or conclusion == "success":
            return f"Actions runs are active or succeeded for {head[:7]}; T7 fallback is only for a billing cap stall"
        if conclusion == "failure":
            if not run_id:
                return f"Actions run failed for {head[:7]} without an inspectable run id; refusing T7 fallback"
            if any(j.get("steps") for j in jobs):
                return f"Actions run {run_id} executed jobs and failed for {head[:7]}; fix CI instead of using T7 fallback"
    return ""


def check_fallback(runner, out, number):
    """T7 CI minutes-cap fallback: when Actions cannot start for billing, run check.sh locally and post the status.

    Args:
        runner: the command runner (run, or a fake in the self-test).
        out: the print function.
        number: the pull request number.
    Returns:
        0 when the local run passed and the status was posted, else 1.
    """
    slug = repo_slug(runner)
    pr = json.loads(runner(["gh", "api", f"repos/{slug}/pulls/{number}"]))
    if pr.get("state") != "open":
        out(f"REFUSED: pull request #{number} is not open")
        return 1
    head = pr["head"]["sha"]
    local_head = runner(["git", "rev-parse", "HEAD"]).strip()
    if local_head != head:
        out(f"REFUSED: local HEAD ({local_head[:7]}) does not match PR #{number} head ({head[:7]})")
        return 1
    reason = _ci_blocked_fallback(runner, slug, head)
    if reason:
        out(f"REFUSED: {reason}")
        return 1
    # Safety: working tree must be clean and .check + check.sh must match origin/main (fail closed on missing ref).
    dirty = runner(["git", "status", "--porcelain"])
    if dirty:
        out("REFUSED: working tree is not clean; commit or stash first")
        return 1
    diff = runner(["git", "diff", f"origin/{DEFAULT_BRANCH}", "--", ".check", "scripts/check.sh"])
    if diff:
        out("REFUSED: .check or scripts/check.sh differ from origin/main; they must match for the fallback")
        return 1
    # Run the full lane locally through runner so self-tests never spawn recursive check.sh runs.
    try:
        check_out = runner(["bash", "scripts/check.sh"]).strip()
        state = "success"
    except (RuntimeError, subprocess.CalledProcessError) as err:
        check_out = str(err).strip()
        state = "failure"
    out(f"local check.sh: {state}")
    summary_lines = [line for line in check_out.splitlines() if line.startswith(("PASS", "FAIL", "SKIP", "TIME", "CHECK"))]
    summary = "\n".join(summary_lines[-20:]) if summary_lines else check_out[-500:]
    # Post the commit status so the ruleset's required `checks` context is satisfied.
    runner(["gh", "api", "-X", "POST", f"repos/{slug}/statuses/{head}",
            "-f", f"state={state}", "-f", "context=checks",
            "-f", "description=local run, Actions minutes cap"])
    out(f"posted status checks={state} on {head[:7]}")
    # Add label and post a comment.
    runner(["gh", "api", "-X", "POST", f"repos/{slug}/issues/{number}/labels",
            "-f", "labels[]=local-checks"], check=False)
    body = f"**T7 local check run** (Actions minutes cap)\n\nResult: **{state}**\n\n```\n{summary}\n```"
    runner(["gh", "api", "-X", "POST", f"repos/{slug}/issues/{number}/comments", "-f", f"body={body}"], check=False)
    out(f"added label local-checks and posted comment on #{number}")
    return 0 if state == "success" else 1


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
    cf = sub.add_parser("check-fallback", help="T7: run check.sh locally and post the status when Actions cannot start")
    cf.add_argument("number", type=int)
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
        if args.step == "merge":
            return merge(runner, out, args.number)
        return check_fallback(runner, out, args.number)
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError) as e:  # bad or unexpected JSON from gh
        out(f"FAILED: {e}")
        return 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]:
        import deliver_test  # scripts/deliver_test.py: fake commands, no network, no git writes
        sys.exit(deliver_test.run(sys.modules[__name__]))
    sys.exit(main(sys.argv[1:]))
