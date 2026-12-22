#!/usr/bin/env python3
"""Self-test of scripts/deliver.py: each subcommand runs against a fake command runner (no git writes, no network).

Run:        python3 scripts/deliver.py --test   (prints DELIVER TEST PASS, exit 0; else the failures, exit 1)
Standard library only.
Network: none.
Writes: none.
Credentials: none.
"""
import json
import pathlib
import tempfile

SLUG_URL = "https://github.com/example-owner/example-repo.git"  # invented sample repository
HEAD_SHA = "a" * 40
GOOD_BODY = "Lane B.\n\nReview: reviewer subagent, 0 MAJOR\nHand steps: none\n"


class Fake:
    """A command runner that answers from a table (first matching prefix) and records every call."""

    def __init__(self, answers, fail=()):
        """answers: list of (command prefix tuple, stdout). fail: prefixes that raise RuntimeError."""
        self.answers, self.fail, self.calls = answers, fail, []

    def __call__(self, cmd, check=True):
        """Record the call and answer it from the table.

        Args:
            cmd: the command (a list).
            check: as in deliver.run: raise RuntimeError for a failing command when True.
        Returns:
            The first matching answer, or "" (also for a failing command when check is False).
        """
        self.calls.append(tuple(cmd))
        if any(tuple(cmd[:len(p)]) == p for p in self.fail):
            if check:
                raise RuntimeError(f"{' '.join(cmd)} failed")
            return ""
        for prefix, answer in self.answers:
            if tuple(cmd[:len(prefix)]) == prefix:
                return answer
        return ""

    def ran(self, prefix):
        """True when a recorded call starts with the prefix."""
        return any(c[:len(prefix)] == prefix for c in self.calls)


def pr_answers(body=GOOD_BODY, state="open", base="main", merged=True):
    """The fake answers for a merge: origin URL, the pull request, the open list and the merge result."""
    pr = {"state": state, "merged": False, "base": {"ref": base}, "head": {"sha": HEAD_SHA, "ref": "claude/x"}, "body": body}
    return [(("git", "remote", "get-url"), SLUG_URL),
            (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
            (("gh", "api", "repos/example-owner/example-repo/pulls?state=open&per_page=100"),
             json.dumps([{"number": 7, "head": {"ref": "claude/x"}}, {"number": 8, "head": {"ref": "claude/y"}}])),
            (("gh", "api", "-X", "PUT"), json.dumps({"merged": merged, "sha": "b" * 40, "message": "blocked"}))]


def case_status(mod, lines):
    """status prints the branch, the changed files and the unpushed commits, and exits 0."""
    fake = Fake([(("git", "branch"), "claude/x"), (("git", "status"), " M a.py"), (("git", "log"), "abc1234 work")])
    code = mod.main(["status"], fake, lines.append)
    ok = code == 0 and "branch: claude/x" in lines and " M a.py" in lines[1] and "abc1234 work" in lines[2]
    broken = Fake([(("git", "branch"), "claude/x")], fail=[("git", "log")])
    return ok and mod.main(["status"], broken, lines.append) == 1 and lines[-1].startswith("FAILED")


def case_commit(mod, lines):
    """commit stages only the named paths, commits with -F, and refuses main and a detached HEAD."""
    fake = Fake([(("git", "branch"), "claude/x"), (("git", "log", "-1"), "abc1234 msg")])
    ok = mod.main(["commit", "--message-file", "m.txt", "a.py", "b.md"], fake, lines.append) == 0
    ok = ok and fake.ran(("git", "add", "--", "a.py", "b.md")) and fake.ran(("git", "commit", "-F", "m.txt"))
    for branch in ("main", ""):
        guard = Fake([(("git", "branch"), branch)])
        ok = ok and mod.main(["commit", "--message-file", "m.txt", "a.py"], guard, lines.append) == 1
        ok = ok and not guard.ran(("git", "add")) and not guard.ran(("git", "commit"))
    return ok


def case_merge(mod, lines):
    """merge lists the other open pull requests, merges with a merge commit pinned to the head, and verifies."""
    fake = Fake(pr_answers())
    ok = mod.main(["merge", "7"], fake, lines.append) == 0
    put = [c for c in fake.calls if c[:4] == ("gh", "api", "-X", "PUT")]
    ok = ok and len(put) == 1 and "merge_method=merge" in put[0] and f"sha={HEAD_SHA}" in put[0]
    ok = ok and fake.ran(("git", "fetch", "origin", "main"))
    ok = ok and fake.calls.index(("git", "fetch", "origin", "main")) < fake.calls.index(("git", "merge-base", "--is-ancestor", HEAD_SHA, "origin/main"))
    return ok and "open: #8 claude/y" in lines and "verified" in lines[-1] and "open: #7 claude/x" not in lines


def case_merge_receipt(mod, lines):
    """merge refuses, before any write, a head tree that is not the check receipt's tree; a matching or absent receipt passes.

    Args:
        mod: the deliver module.
        lines: the list that collects the printed lines.
    Returns:
        True when every check holds.
    """
    tree = "c" * 40
    with tempfile.TemporaryDirectory() as d:
        rec = pathlib.Path(d) / "check-receipt"
        base = pr_answers() + [(("git", "rev-parse", "--git-path"), str(rec)), (("git", "rev-parse", f"{HEAD_SHA}^{{tree}}"), tree)]
        rec.write_text(f"{'d' * 40} full PASS\n")
        stale = Fake(base)
        ok = mod.main(["merge", "7"], stale, lines.append) == 1 and not stale.ran(("gh", "api", "-X", "PUT"))
        ok = ok and "check receipt" in lines[-1]
        rec.write_text(f"{tree} fast PASS\n")
        good = Fake(base)
        ok = ok and mod.main(["merge", "7"], good, lines.append) == 0 and good.ran(("gh", "api", "-X", "PUT"))
        ok = ok and any(x.startswith("WARN: the check receipt is from the fast lane") for x in lines)
        rec.write_text(f"{tree} docs PASS\n")
        del lines[:]
        docs = Fake(base)
        ok = ok and mod.main(["merge", "7"], docs, lines.append) == 0 and any(
            x.startswith("WARN: the check receipt is from the docs lane, not a full test run") for x in lines)
        rec.write_text(f"{tree} full PASS\n")
        del lines[:]
        full = Fake(base)
        ok = ok and mod.main(["merge", "7"], full, lines.append) == 0 and not any("not a full test run" in x for x in lines)
        rec.unlink()
        none = Fake(base)
        ok = ok and mod.main(["merge", "7"], none, lines.append) == 0 and any(x.startswith("WARN: no check receipt") for x in lines)
    return ok and mod.receipt_refusal("", tree) == "" and mod.receipt_refusal(f"{tree} full PASS", "") == ""


def case_merge_refusals(mod, lines):
    """merge refuses, before any write, a closed pull request or another base (a text with no Review: line no longer refuses)."""
    ok = True
    for kwargs in ({"state": "closed"}, {"base": "dev"}):
        fake = Fake(pr_answers(**kwargs))
        ok = ok and mod.main(["merge", "7"], fake, lines.append) == 1 and not fake.ran(("gh", "api", "-X", "PUT"))
    return ok and lines[-1].startswith("REFUSED")


def case_merge_failures(mod, lines):
    """merge exits 1 when GitHub does not merge, when the head is not on origin/main, and on bad or odd JSON.

    Args:
        mod: the deliver module.
        lines: the list that collects the printed lines.
    Returns:
        True when every check holds.
    """
    not_merged = Fake(pr_answers(merged=False))
    ok = mod.main(["merge", "7"], not_merged, lines.append) == 1 and not not_merged.ran(("git", "fetch"))
    lost = Fake(pr_answers(), fail=[("git", "merge-base")])
    ok = ok and mod.main(["merge", "7"], lost, lines.append) == 1 and "NOT FOUND" in lines[-1]
    for answer in ("not json", "[]"):
        bad_json = Fake([(("git", "remote", "get-url"), SLUG_URL), (("gh", "api"), answer)])
        ok = ok and mod.main(["merge", "7"], bad_json, lines.append) == 1 and lines[-1].startswith("FAILED")
    other_host = Fake([(("git", "remote", "get-url"), "https://example.com/a/b.git")])
    return ok and mod.main(["merge", "7"], other_host, lines.append) == 1 and lines[-1].startswith("FAILED")


def case_check_fallback(mod, lines):
    """check-fallback posts the commit status and PR comment on billing-cap stall when HEAD matches and tree is clean.

    Args:
        mod: the deliver module.
        lines: the list that collects the printed lines.
    Returns:
        True when every check holds.
    """
    runs_url = f"repos/example-owner/example-repo/actions/runs?head_sha={HEAD_SHA}&per_page=10"
    no_runs = json.dumps({"workflow_runs": []})
    pr = {"state": "open", "head": {"sha": HEAD_SHA, "ref": "claude/x"}, "body": GOOD_BODY}
    good = Fake([
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), HEAD_SHA),
        (("gh", "api", runs_url), no_runs),
        (("git", "status", "--porcelain"), ""),
        (("git", "diff"), ""),
        (("bash", "scripts/check.sh"), "CHECK PASS: 5 passed, 0 warned, 0 skipped, of 5\n"),
    ])
    ok = mod.main(["check-fallback", "7"], good, lines.append) == 0
    ok = ok and good.ran(("bash", "scripts/check.sh"))
    ok = ok and good.ran(("gh", "api", "-X", "POST", "repos/example-owner/example-repo/statuses/" + HEAD_SHA))
    ok = ok and good.ran(("gh", "api", "-X", "POST", "repos/example-owner/example-repo/issues/7/labels"))
    # Billing-cap stall: Actions run concluded failure with 0 executed jobs -> allowed
    stalled_runs = json.dumps({"workflow_runs": [{"id": 100, "status": "completed", "conclusion": "failure"}]})
    stalled = Fake([
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), HEAD_SHA),
        (("gh", "api", "repos/example-owner/example-repo/actions/runs/100/jobs"), json.dumps({"jobs": []})),
        (("gh", "api", runs_url), stalled_runs),
        (("git", "status", "--porcelain"), ""),
        (("git", "diff"), ""),
        (("bash", "scripts/check.sh"), "CHECK PASS: 5 passed, 0 warned, 0 skipped, of 5\n"),
    ])
    return ok and mod.main(["check-fallback", "7"], stalled, lines.append) == 0


def case_check_fallback_guards(mod, lines):
    """check-fallback refuses HEAD mismatch, active runs, real CI failures with executed jobs, closed PRs, and missing refs.

    Args:
        mod: the deliver module.
        lines: the list that collects the printed lines.
    Returns:
        True when every check holds.
    """
    runs_url = f"repos/example-owner/example-repo/actions/runs?head_sha={HEAD_SHA}&per_page=10"
    pr = {"state": "open", "head": {"sha": HEAD_SHA}, "body": GOOD_BODY}
    # Refused when local HEAD != PR head
    wrong_head = Fake([
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), "0" * 40),
    ])
    ok = mod.main(["check-fallback", "7"], wrong_head, lines.append) == 1 and lines[-1].startswith("REFUSED")
    # Refused when Actions runs are active
    active_run = json.dumps({"workflow_runs": [{"id": 98, "status": "in_progress", "conclusion": None}]})
    blocked = Fake([
        (("gh", "api", "repos/example-owner/example-repo/actions/runs/98/jobs"),
         json.dumps({"jobs": [{"name": "checks", "labels": ["ubuntu-latest"], "steps": []}]})),
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), HEAD_SHA),
        (("gh", "api", runs_url), active_run),
    ])
    ok = ok and mod.main(["check-fallback", "7"], blocked, lines.append) == 1 and lines[-1].startswith("REFUSED")
    # Refused when Actions run actually executed jobs and failed
    real_fail = json.dumps({"workflow_runs": [{"id": 99, "status": "completed", "conclusion": "failure"}]})
    fail_jobs = json.dumps({"jobs": [{"name": "checks", "conclusion": "failure", "steps": [{"name": "Run checks"}]}]})
    failed_ci = Fake([
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), HEAD_SHA),
        (("gh", "api", "repos/example-owner/example-repo/actions/runs/99/jobs"), fail_jobs),
        (("gh", "api", runs_url), real_fail),
    ])
    ok = ok and mod.main(["check-fallback", "7"], failed_ci, lines.append) == 1 and lines[-1].startswith("REFUSED")
    # Refused when git diff origin/main fails (missing ref)
    missing_ref = Fake([
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), HEAD_SHA),
        (("gh", "api", runs_url), json.dumps({"workflow_runs": []})),
        (("git", "status", "--porcelain"), ""),
    ], fail=[("git", "diff")])
    ok = ok and mod.main(["check-fallback", "7"], missing_ref, lines.append) == 1 and lines[-1].startswith("FAILED")
    # Refused when closed PR
    closed = Fake([
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api",), json.dumps({"state": "closed", "head": {"sha": HEAD_SHA}})),
    ])
    return ok and mod.main(["check-fallback", "7"], closed, lines.append) == 1


def selfhosted_fake(runs, jobs_by_id):
    """A Fake for check-fallback with the given workflow runs and a jobs answer for each run id.

    Args:
        runs: the workflow run objects the runs list returns.
        jobs_by_id: a dict of run id to the list of job objects for that run.
    Returns:
        A Fake that answers a clean, matching check-fallback.
    """
    pr = {"state": "open", "head": {"sha": HEAD_SHA}, "body": GOOD_BODY}
    runs_url = f"repos/example-owner/example-repo/actions/runs?head_sha={HEAD_SHA}&per_page=10"
    answers = [
        (("git", "remote", "get-url"), SLUG_URL),
        (("gh", "api", "repos/example-owner/example-repo/pulls/7"), json.dumps(pr)),
        (("git", "rev-parse", "HEAD"), HEAD_SHA),
        (("gh", "api", runs_url), json.dumps({"workflow_runs": runs})),
        (("git", "status", "--porcelain"), ""),
        (("git", "diff"), ""),
        (("bash", "scripts/check.sh"), "CHECK PASS: 5 passed, 0 warned, 0 skipped, of 5\n"),
    ]
    for run_id, jobs in jobs_by_id.items():
        answers.append((("gh", "api", f"repos/example-owner/example-repo/actions/runs/{run_id}/jobs"), json.dumps({"jobs": jobs})))
    return Fake(answers)


def case_check_fallback_selfhosted(mod, lines):
    """A passing self-hosted run is ignored; the run that holds `checks` still decides.

    Args:
        mod: the deliver module.
        lines: the list that collects the printed lines.
    Returns:
        True when every check holds.
    """
    ps51 = {"id": 1, "status": "completed", "conclusion": "success"}
    ps51_jobs = [{"name": "run-ps51", "labels": ["self-hosted", "ps51"], "steps": [{"name": "Run"}]}]
    hosted = [{"name": "checks", "labels": ["ubuntu-latest"], "steps": []}]
    hosted_ran = [{"name": "checks", "labels": ["ubuntu-latest"], "steps": [{"name": "Run checks"}]}]

    # Run check-fallback with ps51 plus the given checks run; return the exit code and the fake.
    def go(checks_run, checks_jobs):
        fake = selfhosted_fake([ps51, checks_run], {1: ps51_jobs, 2: checks_jobs})
        return mod.main(["check-fallback", "7"], fake, lines.append), fake

    # (a) ps51 succeeded + checks failed with 0 steps -> allowed
    code, fake = go({"id": 2, "status": "completed", "conclusion": "failure"}, hosted)
    ok = code == 0 and fake.ran(("bash", "scripts/check.sh"))
    # (b) checks run succeeded -> refused
    code, _ = go({"id": 2, "status": "completed", "conclusion": "success"}, hosted_ran)
    ok = ok and code == 1 and lines[-1].startswith("REFUSED")
    # (c) checks run failed after running steps -> refused
    code, _ = go({"id": 2, "status": "completed", "conclusion": "failure"}, hosted_ran)
    ok = ok and code == 1 and lines[-1].startswith("REFUSED")
    # (d) checks run in progress -> refused
    code, _ = go({"id": 2, "status": "in_progress", "conclusion": None}, hosted)
    return ok and code == 1 and lines[-1].startswith("REFUSED")


CASES = [case_status, case_commit, case_merge, case_merge_receipt, case_merge_refusals, case_merge_failures,
         case_check_fallback, case_check_fallback_guards, case_check_fallback_selfhosted]


def run(mod):
    """Run every case; print DELIVER TEST PASS and return 0, else print the failed cases and return 1."""
    failed = [case.__name__ for case in CASES if not case(mod, [])]
    if failed:
        print("DELIVER TEST FAIL: " + ", ".join(failed))
        return 1
    print(f"DELIVER TEST PASS: {len(CASES)} cases")
    return 0
