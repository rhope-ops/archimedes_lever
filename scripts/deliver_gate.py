#!/usr/bin/env python3
"""Deliver gate: block a commit, push or merge until the session has loaded the deliver skill, and block a push that
runs in the background.

Why: a session (2026-12-15) committed, pushed and merged without the deliver skill, so it skipped the fast review tier
and the one-push rule; and a push it ran in the background was blocked by the pre-push hook while nobody read the
output. Skill text did not prevent it, because the skill was not loaded (the Administrator: "deliver needs a better hook").

Input: the PreToolUse hook JSON (tool_name, tool_input, transcript_path). scripts/check_content.py calls why() from its
hook (`scripts/check.sh --hook`), so .claude/settings.json does not change.
Output: why() returns a block reason, or "" to allow.
Gated: a Bash command that runs `git commit`, `git push`, `scripts/deliver.py commit|merge`, or a `gh api` call to
`pulls/<n>/merge`. Blocked when (a) it is a push and run_in_background is true, or (b) the session record
(transcript_path) has no load of the deliver skill (Skill call, scoped names included, or a Read of
skills/deliver/SKILL.md) after its last compaction (the summary drops the skill text).
Allowed when the record is missing or cannot be read (Antigravity and other hosts have none): only (a) applies there.
Run:        python3 scripts/deliver_gate.py < hook.json   (exit 2 and the reason on stderr when blocked)
Self-test:  python3 scripts/deliver_gate.py --test
Standard library only.
Prevents: a commit, push or merge made without the deliver steps, and a push whose block nobody reads
Network: none.
Writes: none (stderr only).
Credentials: none.
"""
import json
import os
import re
import shlex
import sys
import tempfile

_SEP = (r"(?:^|[;&|(\n]|\$\(|\b(?:ba)?sh\s+-c\s+[\"'])\s*(?:[A-Za-z_]\w*=\S*\s+|(?:env|timeout\s+\S+|nohup|command)\s+)*"
        r"(?:\S*/)?")   # start of a command: env assignments, wrappers and a path before git allowed
GIT = re.compile(_SEP + r"git(?:\s+-[cC]\s+\S+|\s+--?[\w-]+(?:=\S+)?)*\s+(commit|push)\b")
DELIVER_PY = re.compile(r"\bscripts/deliver\.py\s+(commit|merge)\b")
MERGE_API = re.compile(r"\bgh\s+api\b[^;&|\n]*\bpulls/\d+/merge\b|\bgh\s+pr\s+merge\b")
LOADED = re.compile(r'"name"\s*:\s*"Skill"\s*,\s*"input"\s*:\s*\{\s*"skill"\s*:\s*"(?:[\w.-]+:)?deliver"'
                    r'|"name"\s*:\s*"Read"\s*,\s*"input"\s*:\s*\{\s*"file_path"\s*:\s*"[^"]*skills/deliver/SKILL\.md"')
PR_API = re.compile(r"\bgh\s+api\b[^;&|\n]*\brepos/[\w.-]+/[\w.-]+/pulls(?:/\d+)?(?![\w/])")
POLL = re.compile(r"\bsleep\s+\d")
CI_WORDS = re.compile(r"check-runs|check-suites|/statuses\b|/commits/\S*/status\b|actions/runs|\bgh\s+(?:run|pr)\s+(?:watch|checks|view)\b|/pulls/\d+")
BOUNDARY = '"subtype":"compact_boundary"'
LOAD = ('blocked: load the deliver skill first (Skill tool, skill "deliver"; a scoped name such as "anax:deliver" '
        'counts), then run this again. It holds the review tier, the one-push rule and the merge lane.')
POLLING = ('blocked: do not poll CI with sleep. Subscribe to the pull request (subscribe_pr_activity) and end the '
           'turn: a CI result wakes you. Without that tool, check once and report the state.')
NO_ACCEPT = ('blocked: the pull-request text needs a "## Acceptance criteria" section with at least one filled-in '
             'line (.github/pull_request_template.md; pr-guard PR-ACCEPT). Read the template and mirror its headings.')
BACKGROUND = ('blocked: run git push in the foreground and read its last lines; on "blocked" or "error", fix it '
              'before the next step (deliver step 2). A background push hides a pre-push block.')


def gated(cmd):
    """Return "push", "other" or "" for a shell command: does it commit, push or merge?"""
    m = GIT.search(cmd)
    if m and m.group(1) == "push":
        return "push"
    if m or DELIVER_PY.search(cmd) or MERGE_API.search(cmd):
        return "other"
    return ""


def loaded(path):
    """True when the session record shows a deliver load after its last compaction; None when it cannot be read."""
    if not isinstance(path, str) or not path or not os.path.isfile(path):
        return None
    last_load = last_cut = -1
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                if BOUNDARY in line:
                    last_cut = i
                if LOADED.search(line):
                    last_load = i
    except OSError:
        return None
    return last_load > last_cut


def _read_body(path, cmd, cwd):
    """The text of a body=@file, or None when it cannot be read. shlex drops the backslashes of a Windows path
    (C:\\Users\\x becomes C:Usersx), so the path as written in the command is tried too (Windows smoke, 2026-12-19)."""
    raw = [m.strip("\"'") for m in re.findall(r"body=@(\"[^\"]+\"|'[^']+'|\S+)", cmd)]
    for p in [path, *raw]:
        try:
            with open(os.path.join(cwd or ".", os.path.expanduser(p)), encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            continue
    return None


def pr_body(cmd, cwd):
    """The pull-request text a `gh api .../pulls[/<n>]` call sends (the last body=@file or body=text, as gh keeps),
    "" for a new pull request with no body field, or None (not such a call, or the text cannot be read)."""
    m = PR_API.search(cmd)
    if not m:
        return None
    try:
        words = shlex.split(cmd)
    except ValueError:
        return None
    found = None
    for i, w in enumerate(words):
        flag, value = w, None
        if w in ("-f", "-F", "--field", "--raw-field") and i + 1 < len(words):
            value = words[i + 1]
        elif w.startswith(("--field=", "--raw-field=")):
            flag, value = w.split("=", 1)
        elif w.startswith(("-f", "-F")) and len(w) > 2:
            flag, value = w[:2], w[2:]
        if value is None or not value.startswith("body="):
            continue
        value = value[5:]
        if flag in ("-F", "--field") and value.startswith("@"):
            value = _read_body(value[1:], cmd, cwd)
        found = (value,)
    if found is not None:
        return found[0]
    new_pr = m.group(0).rstrip().endswith("/pulls") and "--input" not in words
    return "" if new_pr and any(x.startswith("title=") or x.startswith(("-ftitle=", "-Ftitle=")) for x in words) else None


def accepted(body):
    """True when pr_guard's PR-ACCEPT passes on the text; True also when pr_guard.py is not next to this file."""
    try:
        import pr_guard
    except ImportError:
        return True
    return bool(pr_guard.acceptance_section(body))


def why(event):
    """Block reason for one PreToolUse event (a dict), or "" to allow."""
    if not isinstance(event, dict) or event.get("tool_name") != "Bash":
        return ""
    tool_input = event.get("tool_input")
    cmd = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(cmd, str):
        return ""
    if POLL.search(cmd) and CI_WORDS.search(cmd):
        return POLLING
    body = pr_body(cmd, event.get("cwd"))
    if body is not None and not accepted(body):
        return NO_ACCEPT
    kind = gated(cmd)
    if not kind:
        return ""
    if kind == "push" and tool_input.get("run_in_background") is True:
        return BACKGROUND
    return LOAD if loaded(event.get("transcript_path")) is False else ""


def _record(tmp, *lines):
    """Write a session record with the given JSON lines; return its path."""
    p = os.path.join(tmp, f"r{len(os.listdir(tmp))}.jsonl")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return p


def _test():
    """Self-test: the cases the gate must block and allow."""
    skill = '{"message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"deliver"}}]}}'
    scoped = '{"message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"anax:deliver"}}]}}'
    read = '{"message":{"content":[{"type":"tool_use","name":"Read","input":{"file_path":"/r/.claude/skills/deliver/SKILL.md"}}]}}'
    other = '{"message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"round"}}]}}'
    quoted = '{"message":{"content":[{"type":"tool_use","name":"Bash","input":{"command":"grep \\"skill\\":\\"deliver\\" f"}}]}}'
    cut = '{"type":"system","subtype":"compact_boundary"}'
    with tempfile.TemporaryDirectory() as tmp:
        none, ok, ok2, ok3 = _record(tmp, other), _record(tmp, skill), _record(tmp, scoped), _record(tmp, read)
        stale, fresh, fake = _record(tmp, skill, cut), _record(tmp, cut, skill), _record(tmp, quoted)
        bad_body, good_body = _record(tmp, "## Summary", "x"), _record(tmp, "## Acceptance criteria", "- [x] it works")
        # A body file in a folder whose name holds a backslash: shlex drops it, as it drops each \\ of a Windows path.
        bs_dir = os.path.join(tmp, "a\\b")
        os.makedirs(bs_dir)  # on Windows "a\\b" is a nested folder
        bs_body = os.path.join(bs_dir, "body.md")
        with open(bs_body, "w", encoding="utf-8") as fh:
            fh.write("## Summary\nx\n")

        def ev(cmd, rec, bg=None):
            ti = {"command": cmd} if bg is None else {"command": cmd, "run_in_background": bg}
            return {"tool_name": "Bash", "tool_input": ti, "transcript_path": rec}
        cases = [  # (event, expected reason)
            (ev("git push -u origin b", none), LOAD),
            (ev("cd /r && git -c push.negotiate=true push -u origin b", none), LOAD),
            (ev("git commit -F msg.txt", none), LOAD),
            (ev("GIT_AUTHOR_NAME=x git commit -m t", none), LOAD),
            (ev("python3 scripts/deliver.py merge 12", none), LOAD),
            (ev("gh api -X PUT repos/o/r/pulls/3/merge -f merge_method=merge", none), LOAD),
            (ev("timeout 300 git push origin b", none), LOAD),
            (ev("/usr/bin/git push origin b", none), LOAD),
            (ev("env git push origin b", none), LOAD),
            (ev("bash -c \"git push origin b\"", none), LOAD),
            (ev("gh pr merge 5 --auto --merge", none), LOAD),
            (ev("git push origin b", stale), LOAD),
            (ev("git push origin b", fake), LOAD),
            (ev("git push origin b", ok), ""),
            (ev("git push origin b", ok2), ""),
            (ev("git commit -F m", ok3), ""),
            (ev("git push origin b", fresh), ""),
            (ev("git push origin b", ok, bg=True), BACKGROUND),
            (ev("git push origin b", "/no/such/file", bg=True), BACKGROUND),
            (ev("git commit -m t", ok, bg=True), ""),
            (ev("git push origin b", "/no/such/file"), ""),
            (ev("git push origin b", None), ""),
            (ev("git status --short && git log origin/main..HEAD", none), ""),
            (ev("grep -n 'git push' docs/x.md", none), ""),
            (ev("gh api repos/o/r/pulls/3 --jq .merged", none), ""),
            (ev("python3 scripts/deliver.py status", none), ""),
            (ev("for i in 1 2 3; do gh api repos/o/r/commits/x/check-runs; sleep 50; done", ok), POLLING),
            (ev("sleep 60 && gh api repos/o/r/pulls/3 --jq .mergeable_state", None), POLLING),
            (ev("sleep 5; ls", none), ""),
            (ev("gh api repos/o/r/pulls -f title=t -f body='## Summary\nx'", None), NO_ACCEPT),
            (ev("gh api repos/o/r/pulls -f title=t -f body='## Acceptance criteria\n- [x] tests pass'", None), ""),
            (ev(f"gh api repos/o/r/pulls -f title=t -F body=@{bad_body}", None), NO_ACCEPT),
            (ev(f"gh api -X PATCH repos/o/r/pulls/7 -F body=@{good_body}", None), ""),
            (ev("gh api -X PATCH repos/o/r/pulls/7 -F body=@/no/such/file", None), ""),
            (ev(f"gh api repos/o/r/pulls -f title=t -F body=@{bs_body}", None), NO_ACCEPT),  # a \\ in the path
            (ev("gh api repos/o/r/pulls/7/comments -f body=hi", None), ""),
            (ev("gh api repos/o/r/pulls -f title=t --field=body='## Summary'", None), NO_ACCEPT),
            (ev("gh api repos/o/r/pulls -fbody='## Summary'", None), NO_ACCEPT),
            (ev(f"gh api repos/o/r/pulls -F body=@{good_body} -f body='## Summary'", None), NO_ACCEPT),
            (ev("gh api repos/o/r/pulls -f title=t -f head=b -f base=main", None), NO_ACCEPT),
            (ev("gh api repos/o/r/pulls --jq '.[].number'", None), ""),
            (ev("sleep 2; cat docs/status.md", None), ""),
            (ev("sleep 9; gh api repos/o/r/commits/abc/status", None), POLLING),
            ({"tool_name": "Write", "tool_input": {"command": "git push"}, "transcript_path": none}, ""),
            ({"tool_name": "Bash", "tool_input": "git push", "transcript_path": none}, ""),
        ]
        bad = [(c[0]["tool_input"], why(c[0])[:20], c[1][:20]) for c in cases if why(c[0]) != c[1]]
    for b in bad:
        print("FAIL", b)
    print(f"deliver_gate self-test: {len(cases) - len(bad)}/{len(cases)} passed")
    return 1 if bad else 0


def main():
    """CLI: --test, or one hook event on stdin (exit 2 with the reason when blocked)."""
    if sys.argv[1:] == ["--test"]:
        return _test()
    try:
        reason = why(json.loads(sys.stdin.read()))
    except ValueError:
        return 0
    if reason:
        print("deliver gate: " + reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
