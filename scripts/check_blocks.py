#!/usr/bin/env python3
"""The block lists of scripts/check.sh that are not content patterns: the git commands and file reads that
.claude/settings.json must deny, the outbound tool names that its content-check hook must match, and the template
placeholders that must not stay in a project. Also prevents: a tool that sends content out and that the
content-check hook does not match (KIT-01), and a hook that blocks or says nothing when its kit script is missing (K3).

One home for each list: .claude/settings.json holds a copy of DENY because Claude Code reads only that file, and
`--settings` (run by scripts/check.sh) fails when a rule is missing there. scripts/sync_baseline.py reads DENY for a
project's settings. The placeholder pattern serves first_use_check.py, session_checkin.sh, check.sh
and sync_baseline.py.

Usage:
    python3 scripts/check_blocks.py --settings              # .claude/settings.json denies every rule in DENY and its
                                                            # content-check matcher matches every name in OUTBOUND; exit 1 if not
    python3 scripts/check_blocks.py --placeholders FILE...  # print FILE:LINE for each {{PLACEHOLDER}}; exit 1 if any
    python3 scripts/check_blocks.py --placeholders          # the same for every tracked text file (not the kit's own tools)
    python3 scripts/check_blocks.py --test                  # self-test; prints BLOCKS TEST PASS
Input: the files named, or the repo at the current folder. Output: findings on stdout. Standard library only.
Prevents: .claude/settings.json lacks a deny rule for a destructive git command or a protected file read, or a template placeholder stays in a project
Network: none.
Writes: none (the self-test writes temporary files only).
Credentials: none.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest.mock

# Git commands that can lose work, and reads of key files. scripts/git-hooks/pre-push blocks the push forms for
# every git client; these rules stop the local forms in Claude Code. scripts/worker_guard.py parses the same
# commands for the worker and reviewer subagents. Tags: an agent may make and push one release tag; no rule lets it move
# or delete a tag: scripts/git-hooks/pre-push blocks any push that changes a tag on the remote (the Administrator,
# 2026-11-30; .claude/skills/deliver/release.md "Release").
DENY = [
    "Bash(git *diff*--no-index*)", "Bash(git *diff*--output*)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)",
    "Bash(git reset --hard*)", "Bash(git clean*)", "Bash(*--no-verify*)", "Bash(git *core.hooksPath*)",
    "Bash(git * push*--force*)", "Bash(git * push* -f*)", "Bash(git -* reset --hard*)", "Bash(git -* clean*)",
    "Bash(git stash*)", "Bash(git checkout -- *)", "Bash(git restore *)",
    "Bash(git *hookspath*)", "Bash(git *HOOKSPATH*)", "Bash(git * stash*)", "Bash(git * restore *)",
    "Bash(git * checkout -- *)", "Bash(git checkout .*)", "Bash(git * checkout .*)",
    "Bash(git checkout -f*)", "Bash(git switch -f*)", "Bash(git *--discard-changes*)",
    "Bash(git *push*--follow-t*)", "Bash(git *push*--mirror*)",
    "Bash(git *tag* -d *)", "Bash(git *tag*--delete*)", "Bash(git *tag* -f *)", "Bash(git *tag*--force*)",
    "Bash(git *push* +*)", "Bash(git *update-ref*refs/tags/*)", "Bash(git *push*--tags*)",
    # Irreversible commands (the Administrator, 2026-12-19; docs/plans/2026-12-19-deny-irreversible.md): a push to
    # main or master, rm with recursive and force, a forced branch delete, a repo or release delete. `gh pr merge`
    # and `gh api .../merge` stay allowed. Plain `rm -r`, `rm -f` and `git branch -d` stay allowed.
    "Bash(git *push * main)", "Bash(git *push * main *)", "Bash(git *push *:main)", "Bash(git *push *:main *)",
    "Bash(git *push *heads/main)", "Bash(git *push *heads/main *)", "Bash(git *push * master)",
    "Bash(git *push * master *)", "Bash(git *push *:master)", "Bash(git *push *:master *)",
    "Bash(git *push *heads/master)", "Bash(git *push *heads/master *)", "Bash(git *push*--all*)",
    "Bash(git *push * :)",
    "Bash(rm* -rf*)", "Bash(rm* -fr*)", "Bash(rm* -Rf*)", "Bash(rm* -fR*)", "Bash(rm* -r* -f*)", "Bash(rm* -f* -r*)",
    "Bash(rm* -r* --force*)", "Bash(rm* --force* -r*)", "Bash(rm* -R* -f*)", "Bash(rm* -f* -R*)",
    "Bash(rm* -R* --force*)", "Bash(rm* --force* -R*)", "Bash(rm* --recursive* -f*)", "Bash(rm* -f* --recursive*)",
    "Bash(rm* --recursive* --force*)", "Bash(rm* --force* --recursive*)",
    "Bash(git *branch* -D*)", "Bash(git *branch* -df*)", "Bash(git *branch* -fd*)", "Bash(git *branch* -fD*)",
    "Bash(git *branch* -d* -f*)", "Bash(git *branch* -f* -d*)", "Bash(git *branch* -d* --force*)",
    "Bash(git *branch* --force* -d*)", "Bash(git *branch* --delete* -f*)", "Bash(git *branch* -f* --delete*)",
    "Bash(git *branch* --delete* --force*)", "Bash(git *branch* --force* --delete*)",
    "Bash(gh repo delete*)", "Bash(gh release delete*)", "Bash(gh release -R* delete*)",
    "Bash(gh release --repo* delete*)",
    "Read(./.env)", "Read(./.env.*)", "Read(./**/*.pem)", "Read(./**/*.key)", "Read(./**/id_rsa*)",
    "Read(./**/id_ed25519*)",
]
# Tool names that write files or send content out: the PreToolUse matcher of the content-check hook
# (scripts/check.sh --hook) must match each one (AGENTS.md "Secrets and personal data"; KIT-01/KIT-07, 2026-12-03).
OUTBOUND = [
    "Bash", "Write", "Edit", "NotebookEdit", "SendMessage", "Agent", "Task", "Workflow", "SendUserFile", "WebFetch",
    "WebSearch", "mcp__claude-artifacts__publish_version", "mcp__claude-artifacts__publish_files",
    "mcp__claude-artifacts__edit_version", "mcp__claude-artifacts__db_write", "mcp__claude-artifacts__db_str_replace",
    "mcp__claude-artifacts__reply_comment", "mcp__claude-artifacts__reply_shared_comment",
    "mcp__claude-artifacts__upload_asset", "mcp__Gmail__send_message", "mcp__Gmail__reply", "mcp__Gmail__forward",
    "mcp__Gmail__create_draft", "mcp__Gmail__update_draft", "mcp__Claude_Docs__batch", "mcp__Claude_Docs__update",
    "mcp__Claude_Docs__create", "mcp__Google_Docs__update_doc", "mcp__Google_Drive__create_file",
    "mcp__Google_Sheets__update_values", "mcp__Google_Calendar__create_event", "mcp__ccd_session__spawn_task",
    "mcp__claude-code-remote__send_message", "mcp__claude-code-remote__create_session",
    "mcp__github__create_pull_request", "mcp__github__add_issue_comment",
    # Added 2026-12-12: plugin MCP servers (Slack, Notion, Jira, Linear, Asana, GitHub plugin) and more
    # artifact and session tools that send content out were not matched.
    "mcp__claude-artifacts__db_write_files", "mcp__claude-artifacts__create_from_type",
    "mcp__claude-artifacts__copy_file", "mcp__claude-code-remote__set_session_title",
    "mcp__claude-code-remote__set_session_tags", "mcp__plugin_engineering_slack__slack_send_message",
    "mcp__plugin_engineering_github__create_pull_request", "mcp__plugin_engineering_notion__notion-create-pages",
    "mcp__claude-artifacts__copy_asset", "mcp__claude-artifacts__create_folder",
    "mcp__claude-artifacts__declare_capabilities", "mcp__claude-code-remote__fire_trigger",
    "mcp__claude-code-remote__request_credential", "mcp__ccd_session__start_session", "mcp__ccd_session__dismiss_task",
    "mcp__Gmail__create_label", "mcp__Gmail__update_label", "mcp__Spotify__generate_playlist",
    # Added 2026-12-12: claude.ai connectors in cloud sessions are named mcp__<uuid>__<tool> or
    # mcp__claude_ai_<Name>__<tool>; neither form was matched, so their sends were not scanned.
    "mcp__00000000-0000-4000-8000-000000000000__send_message",
    "mcp__00000000-0000-4000-8000-000000000000__update_doc",
    "mcp__claude_ai_Gmail__create_draft",
]
# The kit's hook entries of .claude/settings.json: (name, SHA-256 of the event, the matcher and the hook object as JSON).
# A project may add hooks of its own; a kit hook that is changed or gone fails `--settings`. The self-test compares this list
# with the kit's own settings.json, so a change there needs a change here.
HOOKS = [
    ("PreToolUse: content check", "8a37dfbf93c1c9821282fc9bc0cc41eee6b10cd6570273810869cff8bf59c54e"),
    ("PreToolUse: preview guard", "cf93dd1355e5929df3dc314d68c4c2bc57717d7911ac3a8ad93b1bb0f5e3bcc6"),
    ("Stop: stop check", "ab68cd4b14d84430a6e27908e14f20cf0eae784eb028c6c254d609fbb0a455ce"),
    ("Stop: stop guard", "794beadc70d33fbdaf12d66657d85927bfc465a015c31027843b15111c126e9e"),
    ("SessionStart: first-use check", "099fdc5b6cd9b0940fd3096981aad0556008c40a70bfe4a15d776e613e2296d9"),
    ("SessionStart: kit install", "011eb5f1d57b7a6bf551c6c89e16083446b7cc9a22c081c7d75090daf7a28ff9"),
    ("SessionStart: session check-in", "561daaa121af8e2dd793da4aca79ae99807befe35cefc8a50f4689ad597ce66a"),
]
CONTENT_HOOK = "check.sh --hook"  # the command of the content-check hook entry
PLACEHOLDER = re.compile(r"\{\{[A-Z_]+\}\}")
# Kit tools and docs that name placeholders on purpose (they fill or explain them).
PLACEHOLDER_TOOLS = {"scripts/session_checkin.sh", "scripts/sync_baseline.py",
                     "scripts/first_use_check.py", "scripts/drift.py", "scripts/check.sh", "scripts/check_blocks.py",
                     "scripts/build_teams_card.py", "docs/templates/TEAMS_CARD.md",
                     "README.md", "docs/KIT_HANDOFF.md"}


def missing_deny(settings_path):
    """The DENY rules that this settings.json does not deny (all of them when the file is missing or broken)."""
    try:
        deny = json.loads(pathlib.Path(settings_path).read_text())["permissions"]["deny"]
    except (OSError, ValueError, KeyError, TypeError):
        return list(DENY)
    return [r for r in DENY if not isinstance(deny, list) or r not in deny]


def unmatched_outbound(settings_path):
    """The OUTBOUND tool names that no PreToolUse matcher of the content-check hook matches.

    Args:
        settings_path: the path of a .claude/settings.json.

    Returns:
        The unmatched names, in OUTBOUND order (all of them when the file is missing or broken, or has no such hook).
    """
    try:
        entries = json.loads(pathlib.Path(settings_path).read_text())["hooks"]["PreToolUse"]
        matchers = [e.get("matcher", "") for e in entries
                    if any(CONTENT_HOOK in str(h.get("command", "")) for h in e.get("hooks", []))]
        patterns = [re.compile(m) for m in matchers if isinstance(m, str)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, re.error):
        return list(OUTBOUND)
    return [n for n in OUTBOUND if not any(p.fullmatch(n) for p in patterns)]


def hook_hashes(settings_path):
    """Return the SHA-256 of each hook entry of a settings.json, in the form of HOOKS, in the order of the file.

    Args:
        settings_path: the path of a .claude/settings.json.

    Returns:
        The hashes; an empty list when the file cannot be read or turns all hooks off.
    """
    try:
        data = json.loads(pathlib.Path(settings_path).read_text(encoding="utf-8"))
        if data.get("disableAllHooks"):
            return []
        return [hashlib.sha256(json.dumps([event, entry.get("matcher"), hook], sort_keys=True).encode()).hexdigest()
                for event, entries in data["hooks"].items() for entry in entries for hook in entry["hooks"]]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def missing_hooks(settings_path):
    """Return the names of the kit hooks that a settings.json does not hold exactly as the kit writes them."""
    have = hook_hashes(settings_path)
    return [name for name, digest in HOOKS if digest not in have]


def missing_script_hooks(settings_path):
    """The hook commands that run a script under $CLAUDE_PROJECT_DIR/scripts/ and do not block on purpose (no
    "exit 2"; not the kit-install entry, which starts with "cd") that, run in an empty project (the kit script is
    missing, as in a cached-mode clone before the kit install), fail or print no line that names
    scripts/check.sh --kit-install (K3, 2026-12-03).

    The hooks run in the bash on PATH, by its full path (Git Bash on Windows). A bare "bash" would not do: Windows looks
    in its system folder before PATH, so on a machine with WSL (the windows-latest runner) it starts
    C:\\Windows\\System32\\bash.exe, which fails with no Linux installed (release smoke, run 49301689239, 2026-12-14).

    Args:
        settings_path: the path of a .claude/settings.json.

    Returns:
        One line per failing command: the start of the command, its exit code and its last output line (empty when all pass).
    """
    hooks = json.loads(pathlib.Path(settings_path).read_text())["hooks"]
    commands = [h.get("command", "") for entries in hooks.values() for e in entries for h in e.get("hooks", [])]
    bad = []
    bash = shutil.which("bash")
    if not bash:
        return ["no bash on PATH (on Windows: Git Bash), so no hook could run"]
    with tempfile.TemporaryDirectory() as project:
        env = {"PATH": "/usr/bin:/bin", "CLAUDE_PROJECT_DIR": project}
        env.update({k: os.environ[k] for k in ("SYSTEMROOT",) if k in os.environ})  # Windows needs it to start a program
        for c in (c for c in commands if '"$CLAUDE_PROJECT_DIR"/scripts/' in c and "exit 2" not in c
                  and not c.startswith("cd ")):
            r = subprocess.run([bash, "-c", c], input="{}", text=True, encoding="utf-8", errors="replace",
                               capture_output=True, env=env, timeout=10)
            if r.returncode != 0 or "scripts/check.sh --kit-install" not in r.stdout + r.stderr:
                said = (r.stderr.strip() or r.stdout.strip()).splitlines()
                bad.append(f"{c[:50] + ('...' if len(c) > 50 else '')}: exit {r.returncode}: {said[-1][:120] if said else '(no output)'}")
    return bad


def windows_lookup(folder):
    """Within the block, subprocess.run starts a bare program name as Windows does on the windows-latest runner: from
    the system folder before PATH, where bash is the WSL launcher (C:\\Windows\\System32\\bash.exe), which fails when
    no Linux is installed. A stand-in in folder/System32 prints the WSL message and exits 1. A path is run as given.

    Args:
        folder: a temporary folder for the stand-in.

    Returns:
        A context manager (the patch of subprocess.run).
    """
    system = pathlib.Path(folder, "System32")
    system.mkdir(exist_ok=True)
    stub = system / "bash"
    stub.write_text("#!/bin/sh\necho 'Windows Subsystem for Linux has no installed distributions.' >&2\nexit 1\n")
    stub.chmod(0o755)
    real = subprocess.run

    def run(args, *rest, **kw):
        """subprocess.run, with a bare "bash" swapped for the stand-in."""
        if isinstance(args, list) and args and args[0] == "bash":
            args = [str(stub), *args[1:]]
        return real(args, *rest, **kw)
    return unittest.mock.patch.object(subprocess, "run", run)


def placeholders(paths):
    """(path, line number, placeholder) for each {{PLACEHOLDER}} in these files; a file that is not text is skipped.

    Args:
        paths: the files to read.

    Returns:
        A list of (path, line number, placeholder).
    """
    found = []
    for p in paths:
        try:
            text = pathlib.Path(p).read_text()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            found += [(str(p), n, m.group()) for m in PLACEHOLDER.finditer(line)]
    return found


def tracked(root="."):
    """The tracked files of the repo at root, without the kit tools that name placeholders on purpose."""
    r = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True)
    return [str(pathlib.Path(root) / f) for f in r.stdout.split("\0") if f and f not in PLACEHOLDER_TOOLS]


def deny_matches(command):
    """Return the first Bash deny rule of DENY that matches the command (Claude Code glob: * is any text), or "".

    Args:
        command: a shell command line.

    Returns:
        The matching rule text, or "" when none matches.
    """
    for rule in DENY:
        if rule.startswith("Bash(") and rule.endswith(")"):
            rx = "^" + ".*".join(re.escape(part) for part in rule[5:-1].split("*")) + "$"
            if re.match(rx, command, re.S):
                return rule
    return ""


def corpus_failures():
    """Run the shared bypass corpus (scripts/guard_bypass_corpus.json) through the DENY rules.

    Returns:
        The wrong cases as text (empty when every case behaves as the corpus says).
    """
    path = pathlib.Path(__file__).resolve().parent / "guard_bypass_corpus.json"
    if not path.is_file():
        return ["scripts/guard_bypass_corpus.json is missing (the shared bypass corpus)"]
    bad = []
    for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
        if "settings_deny" in case["guards"] and bool(deny_matches(case["cmd"])) != (case["expect"] == "block"):
            bad.append(f"{case['cmd']} (corpus: {case['expect']})")
    return bad


def missing_hook_cases(folder, ok):
    """The self-test cases of missing_script_hooks: a hook that says so passes, also under the Windows lookup; one that
    fails is reported.

    Args:
        folder: a temporary folder.
        ok: the self-test's result function (label, good).
    """
    s = pathlib.Path(folder, "hooks.json")
    says = ('f="$CLAUDE_PROJECT_DIR"/scripts/x.py; [ -f "$f" ] || { echo "x: scripts/x.py is missing (cached mode: '
            'run scripts/check.sh --kit-install)"; exit 0; }; python3 "$f"')
    s.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"command": says}]}]}}))
    ok("missing-script hook: one that says so and exits 0 passes", missing_script_hooks(s) == [])
    with windows_lookup(folder):
        ok("missing-script hook: the bash on PATH runs it, not a bare name Windows finds in its system folder first",
           missing_script_hooks(s) == [])
    s.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"command": 'f="$CLAUDE_PROJECT_DIR"/scripts/x.py; '
                                                                       '[ -f "$f" ] || exit 1'}]}]}}))
    ok("missing-script hook: one that fails is reported", len(missing_script_hooks(s)) == 1)


def changed_hook_cases(settings_path, ok):
    """The self-test cases of missing_hooks: a changed command, a changed limit, a hook that is gone, all hooks off, an own hook.

    Args:
        settings_path: this repo's settings.json.
        ok: the function that prints one result.
    """
    text = pathlib.Path(settings_path).read_text(encoding="utf-8")
    first = HOOKS[0][0]
    with tempfile.TemporaryDirectory() as d:
        copy = pathlib.Path(d, "settings.json")

        def names(change):
            """Return missing_hooks() of the settings after change(data)."""
            data = json.loads(text)
            change(data)
            copy.write_text(json.dumps(data), encoding="utf-8")
            return missing_hooks(copy)
        entry = next(e for e, m in enumerate(json.loads(text)["hooks"]["PreToolUse"]) if CONTENT_HOOK in str(m))
        ok("kit hooks: a changed command is reported",
           names(lambda x: x["hooks"]["PreToolUse"][entry]["hooks"][0].update(command="bash scripts/check.sh --hook || true")) == [first])
        ok("kit hooks: a changed matcher is reported", names(lambda x: x["hooks"]["PreToolUse"][entry].update(matcher="^Bash$")) == [first])
        ok("kit hooks: a hook that is gone is reported", names(lambda x: x["hooks"]["PreToolUse"].pop(entry)) == [first])
        ok("kit hooks: all hooks off: each one is reported", names(lambda x: x.update(disableAllHooks=True)) == [n for n, _ in HOOKS])
        ok("kit hooks: a project's own hook is allowed",
           names(lambda x: x["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": "true"}]})) == [])


def self_test():
    """Check the deny comparison and the placeholder scan on temporary files.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    fails = []

    def ok(label, good):
        """Print one result line and remember a failure."""
        print(("ok   " if good else "FAIL ") + label)
        if not good:
            fails.append(label)
    with tempfile.TemporaryDirectory() as d:
        s = pathlib.Path(d, "settings.json")
        ok("no settings file: every rule is missing", missing_deny(s) == DENY)
        s.write_text("{not json")
        ok("a broken settings file: every rule is missing", missing_deny(s) == DENY)
        s.write_text(json.dumps({"permissions": {"deny": DENY + ["Bash(own rule*)"]}}))
        ok("all rules and a project rule: none missing", missing_deny(s) == [])
        s.write_text(json.dumps({"permissions": {"deny": DENY[1:]}}))
        ok("one rule removed: it is reported", missing_deny(s) == DENY[:1])
        s.write_text(json.dumps({"permissions": {"deny": "x"}}))
        ok("deny of a wrong type: every rule is missing", missing_deny(s) == DENY)
        hook = {"type": "command", "command": "bash scripts/check.sh --hook || exit 2"}
        s.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "^(Bash|Write)$", "hooks": [hook]}]}}))
        ok("a narrow matcher: the other outbound names are reported", unmatched_outbound(s) == OUTBOUND[2:])
        s.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": ".*", "hooks": [{"command": "other"}]}]}}))
        ok("no content-check hook: every outbound name is reported", unmatched_outbound(s) == OUTBOUND)
        s.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "^(Bash|.*)$", "hooks": [hook]}]}}))
        ok("a matcher that matches all: none reported", unmatched_outbound(s) == [])
        f = pathlib.Path(d, "a.md")
        f.write_text("# {" + "{PROJECT_NAME}}\nplain {" + "{...}} and {" + "{lower}}\nby {" + "{OWNER}}\n")
        ok("placeholders: found with line numbers", [(n, v) for _, n, v in placeholders([f])]
           == [(1, "{" + "{PROJECT_NAME}}"), (3, "{" + "{OWNER}}")])
        pathlib.Path(d, "b.bin").write_bytes(b"\xff\xfe\x00{" + b"{X}}")
        ok("placeholders: a file that is not text is skipped",
           placeholders([pathlib.Path(d, "b.bin"), pathlib.Path(d, "none")]) == [])
        missing_hook_cases(d, ok)
    wrong = corpus_failures()
    ok("shared bypass corpus: every case is as the corpus says" + (f" (wrong: {wrong})" if wrong else ""), not wrong)
    here = pathlib.Path(__file__).resolve().parent.parent / ".claude/settings.json"
    if here.is_file():
        ok("this repo's settings.json denies every rule", missing_deny(here) == [])
        gaps = unmatched_outbound(here)
        ok("this repo's content-check matcher matches every outbound tool" + (f" (missing: {gaps})" if gaps else ""),
           gaps == [])
        ok("this repo's settings.json holds every kit hook of HOOKS", missing_hooks(here) == [])
        if (here.parent.parent / "kit.config.json").is_file():
            ok("HOOKS lists every hook of the kit's settings.json, in order", hook_hashes(here) == [h for _, h in HOOKS])
        changed_hook_cases(here, ok)
        bad = missing_script_hooks(here)
        ok("a hook whose script is missing says so in one line and does not block" + (f" (failing: {bad})" if bad else ""),
           not bad)
    print("BLOCKS TEST " + ("FAIL" if fails else "PASS"))
    return 1 if fails else 0


def main(argv):
    """Run the mode the command line names; return the exit code.

    Args:
        argv: the command-line arguments, without the script name.

    Returns:
        The exit code: 0 pass, 1 fail, 2 for a usage error.
    """
    if argv[:1] == ["--test"]:
        return self_test()
    if argv[:1] == ["--settings"]:
        gone = missing_deny(".claude/settings.json")
        for r in gone:
            print("FAIL  .claude/settings.json does not deny: " + r)
        gaps = unmatched_outbound(".claude/settings.json")
        for n in gaps:
            print("FAIL  the content-check hook matcher in .claude/settings.json does not match: " + n)
        off = missing_hooks(".claude/settings.json")
        for n in off:
            print(f"FAIL  the kit hook \"{n}\" in .claude/settings.json is changed or gone: restore it (the kit sync writes it)")
        bad = gone or gaps or off
        print(f"BLOCKS {'FAIL' if bad else 'PASS'}: {len(DENY) - len(gone)} of {len(DENY)} deny rules, "
              f"{len(OUTBOUND) - len(gaps)} of {len(OUTBOUND)} outbound tools, "
              f"{len(HOOKS) - len(off)} of {len(HOOKS)} kit hooks in .claude/settings.json")
        return 1 if bad else 0
    if argv[:1] == ["--placeholders"]:
        found = placeholders(argv[1:] or tracked())
        for path, n, val in found:
            print(f"{path}:{n}: {val}")
        return 1 if found else 0
    print(__doc__.split("Usage:")[1].split("Input:")[0], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
