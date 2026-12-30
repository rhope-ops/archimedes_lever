#!/usr/bin/env python3
"""Move an app's kit workflow pins to the minor tag of its synced kit.

Run in an app folder after `sync_baseline.py --apply`. It reads the version from `.check.lock` and rewrites each
`uses: rhope-ops/archimedes_lever/.github/workflows/<file>@<ref>` line in `.github/workflows/*.y*ml` to `@vX.Y`.
Other `uses:` lines stay. From v3.0 it also removes the line `clm_tests:` of a caller: reusable-ps51.yml has no such input now, and
GitHub starts no job for a caller that passes an unknown input. From v3.3 it also brings the callers of reusable-ps51.yml and
reusable-local-checks.yml to the kit's template: the permissions (GitHub starts no job without them) and the draft lane. That lane was
in the template from 2026-12-18, and five apps never got it. Prints one line per changed file, and one for each part that it cannot place.
Without a place for the permissions it stops with an error.
Prevents: an app that keeps an old patch pin after a sync, so the kit workflow pins check fails (kit v1.14.0 fleet test).
Network: none.
Writes: the app's `.github/workflows/*.yml` and `*.yaml` files, in place.
Credentials: none.
Usage: python3 move_kit_pins.py [app folder]   |   python3 move_kit_pins.py --test
"""
import json
import pathlib
import re
import sys
import tempfile

PAT = re.compile(r"(uses:\s*['\"]?rhope-ops/archimedes_lever/\.github/workflows/[^\s'\"@]+)@[^\s'\"#@]+")

CLM = re.compile(r"(?m)^ +clm_tests:[^\n]*\n")   # one line in each caller; the value was never read after 2026-12-18

# The callers of the two test workflows, and the permissions that each workflow asks for.
CALLERS = {"ps51": ("contents", "checks"), "local-checks": ("contents", "issues", "pull-requests", "actions")}
PERM = re.compile(r"(?m)^permissions: \{ ?([^}\n]*?) ?\}")
DRAFT_NAME = ("    name: ${{ github.event_name == 'pull_request' && github.event.pull_request.draft && 'draft' || 'runner' }}"
              "   # a light run of a draft never has the name of the required check\n")
DRAFT_ON = ("on:\n  # ready_for_review: a draft runs the light checks only (draft_fast); marking it ready runs the full checks.\n"
            "  pull_request:\n    types: [opened, synchronize, reopened, ready_for_review]\n  workflow_dispatch:\n")


def lanes(text, name):
    """Give a caller the permissions of the kit's template, and a caller that runs on pull requests also the draft lane.

    Args:
        text: the text of the caller file.
        name: its name for the messages.

    Returns:
        The new text. A caller of no test workflow stays as it is.
    """
    kinds = [k for k in CALLERS if f"/workflows/reusable-{k}.yml@" in text]
    if not kinds:
        return text
    now = PERM.search(text)
    have = [p.strip() for p in now.group(1).split(",") if p.strip()] if now else []
    want = have + [f"{p}: read" for k in kinds for p in CALLERS[k] if p not in {h.split(":")[0] for h in have}]
    want = "permissions: { " + ", ".join(dict.fromkeys(want)) + " }"
    parts = [("permissions", want, PERM.pattern, lambda _m: want)]
    if re.search(r"(?m)^(on: \[pull_request|  pull_request:)", text):   # main-checks.yml runs by the clock: no draft there
        parts += [("the triggers", "ready_for_review]", r"(?m)^on: \[pull_request, workflow_dispatch\]\n", lambda _m: DRAFT_ON),
                  ("the job name", "&& 'draft' || 'runner'", r"(?m)(?<=^  runner:\n)(?=    uses:)", lambda _m: DRAFT_NAME),
                  ("draft_fast", "draft_fast: true", r"(?m)^ +runs_on: [^\n]*\n", lambda m: m.group(0) + "      draft_fast: true\n")]
    for part, has, pat, new in parts:
        if has in text:
            continue
        done = re.sub(pat, new, text, count=1)
        if done == text:
            say = f"pins: {name}: {part} not placed; copy it from the kit's docs/templates/workflows/{kinds[0]}.yml"
            if part == "permissions":   # GitHub would start no job, and nothing would say why
                raise SystemExit(say)
            print(say)
        text = done
    return text


def move(folder):
    """Rewrite the kit pins of one app folder; return the list of changed file paths."""
    root = pathlib.Path(folder)
    ver = json.loads((root / ".check.lock").read_text(encoding="utf-8")).get("version", "")
    want = "v" + ".".join(ver.split(".")[:2]) if ver else ""
    changed = []
    for f in sorted((root / ".github/workflows").glob("*.y*ml")) if want else []:
        t = f.read_text(encoding="utf-8")
        u = PAT.sub(lambda m: m.group(1) + "@" + want, t)
        if u != t or PAT.search(t):
            u = CLM.sub("", u) if int(ver.split(".")[0]) >= 3 else u
            u = lanes(u, f.relative_to(root).as_posix()) if [int(x) for x in ver.split(".")[:2]] >= [3, 3] else u
        if u != t:
            f.write_text(u, encoding="utf-8")
            changed.append(f.relative_to(root).as_posix())
            print(f"pins: {f.relative_to(root).as_posix()} -> @{want}")
    return changed


def selftest():
    """Check one kit pin moves and another repo's pin stays; return the exit code."""
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / ".github/workflows").mkdir(parents=True)
        (r / ".check.lock").write_text(json.dumps({"version": "1.15.0"}))
        (r / ".github/workflows/a.yml").write_text(
            "    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-check.yml@v1.13.0  # kit\n"
            "    uses: 'rhope-ops/archimedes_lever/.github/workflows/reusable-ps51.yml@v1.14'\n"
            "    uses: actions/checkout@v4\n")
        changed = move(r)
        t = (r / ".github/workflows/a.yml").read_text()
        caller = "    with:\n      clm_tests: \"\"\n      ps_paths: x\n"
        (r / ".github/workflows/a.yml").write_text(t + caller)
        kept = move(r) == [] and caller in (r / ".github/workflows/a.yml").read_text()
        (r / ".check.lock").write_text(json.dumps({"version": "3.0.0"}))
        (r / ".github/workflows/b.yml").write_text(caller)
        gone = move(r) == [".github/workflows/a.yml"] and (r / ".github/workflows/a.yml").read_text().endswith("    with:\n      ps_paths: x\n")
        ok = (kept and gone and (r / ".github/workflows/b.yml").read_text() == caller and
              changed == [".github/workflows/a.yml"] and t.count("@v1.15") == 2 and "actions/checkout@v4" in t)
        # From v3.3: an old caller gets what the kit's template has; a second run changes nothing.
        old = ("on: [pull_request, workflow_dispatch]\npermissions: { contents: read }\njobs:\n  runner:\n"
               "    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-ps51.yml@v3.1\n    with:\n      runs_on: x\n      ps_paths: y\n")
        (r / ".check.lock").write_text(json.dumps({"version": "3.3.0"}))
        (r / ".github/workflows/a.yml").write_text(old)
        move(r)
        t = (r / ".github/workflows/a.yml").read_text()
        clock = ("on:\n  schedule:\n    - cron: x\npermissions: { contents: read, issues: write }\n"
                 "    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-ps51.yml@v3.3\n      runs_on: x\n"
                 "    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-local-checks.yml@v3.3\n")
        ok = ok and lanes(clock, "c") == clock.replace("issues: write", "issues: write, checks: read, pull-requests: read, actions: read")
        ok = ok and move(r) == [] and t == (DRAFT_ON + "permissions: { contents: read, checks: read }\njobs:\n  runner:\n" + DRAFT_NAME +
                                            "    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-ps51.yml@v3.3\n    with:\n"
                                            "      runs_on: x\n      draft_fast: true\n      ps_paths: y\n")
    print("MOVE KIT PINS TEST PASS" if ok else "MOVE KIT PINS TEST FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(selftest())
    move(sys.argv[1] if len(sys.argv) > 1 else ".")
