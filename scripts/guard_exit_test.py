#!/usr/bin/env python3
"""Prove that each guard ends with a nonzero exit code on a bad sample, and that its tests see a broken guard (kit only).

Usage:
    python3 scripts/guard_exit_test.py            # both parts; prints GUARD EXIT TEST PASS or FAIL
    python3 scripts/guard_exit_test.py --exit     # part 1 only
    python3 scripts/guard_exit_test.py --mutants  # part 2 only

Part 1: the command that scripts/check.sh runs, in a temporary copy of the kit. The clean copy must give exit 0, and the
copy with one planted defect must give a nonzero exit. A self-test that calls the functions only does not prove this.
Part 2: one rule of a guard is switched off in a copy; the guard's own self-test (or part 1's command) must then fail.
Part 3 (always): a test that makes a Git repo clears the variables of a Git hook. With GIT_DIR of the real repo, its
"git init" and "git commit" write there.
Inputs: the tracked and untracked files of this repo.
Outputs: one ok or FAIL line for each case, the time, then the result line; exit 0 or 1.
Prevents: a guard that prints FAIL and ends with exit 0, and a rule that no test covers.
Network: none.
Writes: temporary folders only.
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import concurrent.futures
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
GIT = ("git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")
ID_SAMPLE = "id 123-45-" + "6789"   # the invented sample of check_content_test.py

# Part 1: (name, command, {file: new text, or (old, new) for one replacement, or None to delete}).
# A 4th value plants files in the clean copy first. A name that starts with "=" is not run on the clean copy (the kit has nothing for that command to read).
EXIT_CASES = [
    ("nipr_guard", "scripts/nipr_guard.py", {"scripts/zz.ps1": "Test-Net" + "Connection example\n"}),
    ("fleet_guard", "scripts/fleet_guard.py --only lessons", {"docs/LESSONS_LEARNED.md": ("", "\n- **Planted lesson.** A text.\n")}),
    ("check_content", "scripts/check_content.py --all", {"docs/zz.md": ID_SAMPLE + "\n"}),
    ("check_blocks", "scripts/check_blocks.py --settings", {".claude/settings.json": ('      "Bash(git reset --hard*)",\n', "")}),
    ("code_standard", "scripts/code_standard.py", {"scripts/zz.py": "def a_fn(x):\n    return x\n"}),
    ("check_ps51_types", "scripts/check_ps51_types.py", {"tests/ps/zz.ps1": '[System.IO.Compression.ZipFile]::OpenRead("a.zip")\n'}),
    ("check_built_strings", "scripts/check_built_strings.py",
     {"scripts/zz.py": '"""D."""\nM = "jane" + ' + 'chr(64) + "make.powerautomate.apps' + 'platform.us"\n'}),
    ("check_docs", "scripts/check_docs.py", {"docs/zz.md": "[a](no-such-file.md)\n"}),
    ("plain_text", "scripts/plain_text.py", {"docs/zz.md": "The app doesn't start now.\n"}),
    ("toolchain_check", "scripts/toolchain_check.py", {"requirements.txt": ("\nbandit==1.9.4", "\nbandit==1.9.3")}),
    ("workflow_check", "scripts/workflow_check.py",
     {".github/workflows/zz.yml": "on: [push]\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n"
                                  "      - run: scripts/check.sh\n        continue-on-error: true\n"}),
    ("check_blocks hooks", "scripts/check_blocks.py --settings", {".claude/settings.json": ("check.sh --hook || exit 2", "check.sh --hook || true")}),
    ("workflow_pins", "scripts/workflow_pins.py",
     {"docs/templates/workflows/ps51.yml": ("    with:\n", "    with:\n      no_such_input: true\n")}),
    ("tile_check", "scripts/tile_check.py", {"docs/brand/marks/rho/rho-app-blue.svg": ("", "<!-- -->")}),
    ("usaf_palette", "scripts/usaf_palette.py", {"docs/brand/usaf.css": ("", "\n:root{--usaf-blue:#123456}\n")}),
    ("marks", "scripts/marks.py --check", {"docs/brand/marks/rho/rho-usaf.svg": ("", "<!-- -->")}),
    ("release_guard", "scripts/release_guard.py", {"KIT_VERSION": "9.9.9\n"}),
    ("log_check", "scripts/log_check.py --decisions",
     {"docs/DECISIONS.md": ("", "| 2026-12-21 | Scope: the kit. ZZ. | the Administrator | - |\n")},
     {"docs/DECISIONS.md": '# Decisions\n\n| Date | Decision | By | Last |\n|---|---|---|---|\n'
                           '| 2026-12-20 | Scope: the kit. AA. | the Administrator ("Yes", 2026-12-20) | - |\n'}),
    ("check_instructions", "scripts/check_instructions.py",
     {"docs/MAINTAINER_RUNBOOK.md": ("", "\n## Zz\n\n1. Click **A** as needed and do the appropriate thing, see step 3.\n2. Click **B**.\n")}),
    ("=check_round", "scripts/check_round.py", {"go.md": "# Go\n\n## Round 1\n\n**Size:** 45 minutes, 39 steps\n\n1. Click `No Such Line`.\n"}),
    ("=readme_script_check", "scripts/readme_script_check.py", {".check": ("", "\nreadme-scripts: 1\n")}),
    ("=build_site", "scripts/build_site.py --check", {"README.md": ("", "\n<!-- site:zz -->\nx\n<!-- /site -->\n")}),
    ("=check_lock", "scripts/check_lock.py --verify", {".check.lock": "{not json\n"}),
    ("=check_fleet_reuse", "scripts/check_fleet_reuse.py", {"docs/standards/fleet-api.json": None}),
]

# Part 2: (script, text of the rule, its replacement, test command; "" = "<script> --test"). The text must be in the
# script exactly once, so a changed rule fails here and its case is updated with it.
MUTANTS = [
    ("nipr_guard.py", "Test-Connection|Test-NetConnection|Test-WSMan", "Test-Connection|Test-WSMan", ""),
    ("nipr_guard.py", "if RE_IEX.search(line) or RE_SB_CREATE", "if RE_SB_CREATE", ""),
    ("fleet_guard.py", "col = next((i for i, b in enumerate(raw) if b >= 0x80), -1)", "col = -1", "scripts/fleet_guard_test.py"),
    ("check_ps51_types.py", "if asm and asm.lower() not in loaded:", "if False:", ""),
    ("check_lock.py", "if not matches(root, rel, want):", "if False:", ""),
    ("check_built_strings.py", "if text_ in allow:", "if True:", ""),
    ("check_docs.py", "if target(rel, u) not in here]", "if False]", ""),
    ("check_docs.py", "if url in was and path not in before:", "if url in was:", ""),
    ("plain_text.py", "if count > limit or aside > SENTENCE_WORDS:", "if False:", ""),
    ("plain_text.py", "key(rule, unit) not in before[1]", "True", ""),
    ("marks.py", 'if not p.is_file() or p.read_text(encoding="utf-8") != t]', "if not p.is_file()]", ""),
    ("tile_check.py", "if name in kit and (root / rel).is_file() and digest(root / rel) != kit[name]:", "if False:", ""),
    ("release_guard.py", "if not deleted and not v1_reset:", "if False:", ""),
    ("workflow_pins.py", "if ref != tag:", "if False:", ""),
    ("workflow_check.py", "if not good and not", "if False and not", ""),
    ("code_standard.py", "value <= before.get(was(key), -1)", "True", ""),
    ("check_content_scan.py", 'SECRET += [(low, re.compile(rx)) for low, rx in TOKENS.values()]', "", "scripts/check_content.py --test"),
    ("check_round.py", "        _quote_findings(at, line, src, bar_texts, extra_skip, bad)\n", "", ""),
    ("check_fleet_reuse.py", "if RE_PS_HTTPLISTENER.search(code):", "if False:", ""),
    ("check_blocks.py", "return [r for r in DENY if not isinstance(deny, list) or r not in deny]", "return []", ""),
    ("log_check.py", "        elif missing(c):", "        elif False:", ""),
    ("usaf_palette.py", 'css.read_text(encoding="utf-8") != render_css(tokens)', "False", ""),
]


def environment():
    """Return the environment of every command here: no git or check.sh setting of the caller, and no user git config."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CHECK_"))}
    return dict(env, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def template(folder):
    """Make the base copy: a clone of this repo with the working tree's files, committed as its origin/main.

    Args:
        folder: the new folder.
    """
    env = environment()
    # No automatic maintenance in this repo: "git commit" starts it, and it can write in .git while a case copies the folder.
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", "-c", "maintenance.auto=false", "-c", "gc.auto=0",
                    str(ROOT), str(folder)], env=env, check=True)
    out = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for rel in sorted({r for r in out.split("\0") if r and (ROOT / r).is_file()}):
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, folder / rel)
    subprocess.run([*GIT, "add", "-A"], cwd=folder, env=env, check=True)
    subprocess.run([*GIT, "commit", "-q", "--allow-empty", "-m", "base"], cwd=folder, env=env, check=True)
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=folder, env=env, check=True)


def plant(folder, edits):
    """Write the planted files of one case and stage them, so a guard that reads git ls-files sees them.

    Args:
        folder: the copy of the repo.
        edits: {file: text, (old, new) or None}; an old text of "" appends new.
    """
    for rel, value in edits.items():
        path = folder / rel
        if value is None:
            path.unlink()
            continue
        if isinstance(value, tuple):
            old, new = value
            text = path.read_text(encoding="utf-8")
            if old and text.count(old) != 1:
                raise ValueError(f"{rel}: the text to replace is there {text.count(old)} times, not once: {old[:60]!r}")
            value = text.replace(old, new) if old else text + new
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    subprocess.run([*GIT, "add", "-A"], cwd=folder, env=environment(), check=True)


def run(folder, command):
    """Run one command of the copy with this Python; return (exit code, last output lines).

    Args:
        folder: the copy of the repo.
        command: the script and its arguments.
    """
    done = subprocess.run([sys.executable, *command.split()], cwd=folder, env=environment(), capture_output=True, text=True, timeout=300, check=False)
    return done.returncode, " | ".join((done.stdout + done.stderr).strip().splitlines()[-2:])[:300]


def exit_case(base, work, case):
    """Run one part 1 case.

    Args:
        base: the base copy.
        work: the folder for this case's copy.
        case: one row of EXIT_CASES.

    Returns:
        (True when the case passes, the result line).
    """
    name, command, edits, *clean = case
    shutil.copytree(base, work, symlinks=True)
    if clean:
        plant(work, clean[0])
    if not name.startswith("="):
        code, last = run(work, command)
        if code != 0:
            return False, f"exit: {name}: the clean copy gives exit {code}: {last}"
    plant(work, edits)
    code, last = run(work, command)
    ok = code != 0 and "Traceback" not in last
    return ok, f"exit: {name.lstrip('=')}: bad sample gives exit {code}" + ("" if ok else f": {last}")


def mutant_case(base, work, case):
    """Run one part 2 case.

    Args:
        base: the base copy.
        work: the folder for this case's copy.
        case: one row of MUTANTS.

    Returns:
        (True when the case passes, the result line).
    """
    script, old, new, command = case
    shutil.copytree(base, work, symlinks=True)
    plant(work, {f"scripts/{script}": (old, new)})
    code, _ = run(work, command or f"scripts/{script} --test")
    return code != 0, f"mutant: {script}: {old.strip()[:60]}" + ("" if code else ": the self-test still passes")


def git_env_case():
    """Look for a script that runs "git init" and keeps the Git variables of its caller.

    Returns:
        (True when there is none, the result line).
    """
    # ["git", ..., "init", ...] or a helper call ("init", "-q") in Python; git [options] init [anything] in a shell line
    init = re.compile(r"""["']git["'][^\n\])]*,\s*["']init["']|["']init["'], *["']-|\bgit(?: -[\w-]+(?:[= ][^\s;|&]+)?)* init\b(?![-:=,.")`'])""")
    samples = ('["git", "init", d]', '["git", "init"]', 'run(["git", "-C", d, "init"])', '("init", "-q", d)', '  git init "$d"', "git init --quiet",
               "(cd x && git -c a.b=c init -q .)", "git -C $d init", 'ok "a" "$(git init "$d")"')
    missed = [text for text in samples if not init.search(text)]
    clear = re.compile(r"--local-env-vars|^unset GIT_DIR ", re.M)
    paths = [p for d in ("scripts", "scripts/git-hooks", "tests", "evals") for p in (ROOT / d).glob("*") if p.is_file()]
    texts = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8", errors="replace") for p in paths}
    # These give each Git command its own environment with no GIT_ name; token_log.py: its self-test is token_log_test.py.
    own_env = {"scripts/release_smoke.py", "scripts/stop_check.py", "scripts/token_log.py"}
    makes = [name for name, text in texts.items() if init.search(text) and name not in own_env]
    keeps = sorted(name for name in makes if not clear.search(texts[name]))
    return bool(len(makes) > 20 and not keeps and not missed), (f"git variables: {len(makes)} scripts make a repo; these keep GIT_DIR of a hook: "
                                                                f"{keeps}; forms of git init not seen: {missed}")


def main(argv):
    """Run the parts that argv names (default: both).

    Args:
        argv: the command line arguments.

    Returns:
        The exit code: 0 pass, 1 fail, 2 for a usage error.
    """
    if [a for a in argv if a not in ("--exit", "--mutants", "--test")]:
        print(__doc__)
        return 2
    both = "--exit" not in argv and "--mutants" not in argv
    jobs = [(exit_case, c) for c in EXIT_CASES if both or "--exit" in argv] + [(mutant_case, c) for c in MUTANTS if both or "--mutants" in argv]
    start, bad = time.monotonic(), 0
    with tempfile.TemporaryDirectory() as tmp:
        top = pathlib.Path(tmp)
        template(top / "base")
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
            found = [pool.submit(fn, top / "base", top / f"c{i}", case) for i, (fn, case) in enumerate(jobs)]
            for item, (_, case) in zip(found, jobs, strict=True):
                try:
                    ok, line = item.result()
                except (OSError, ValueError, subprocess.SubprocessError) as err:
                    ok, line = False, f"{case[0]}: {err}"
                bad += not ok
                print(("ok   " if ok else "FAIL ") + line)
    ok, line = git_env_case()
    bad += not ok
    print(("ok   " if ok else "FAIL ") + line)
    print(f"TIME  {len(jobs)} cases, {time.monotonic() - start:.1f} s")
    print("GUARD EXIT TEST PASS" if not bad else f"GUARD EXIT TEST FAIL: {bad} of {len(jobs)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
