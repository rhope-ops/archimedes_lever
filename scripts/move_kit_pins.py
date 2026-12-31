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

# What reusable-local-checks.yml asks for: a caller must give each one, or GitHub starts no job. reusable-ps51.yml asks for "contents" only.
ASKS = ("contents", "issues", "pull-requests", "actions")
PERM = re.compile(r"(?m)^permissions: \{ ?([^}\n]*?) ?\}")
DRAFT_NAME = ("    name: ${{ github.event_name == 'pull_request' && github.event.pull_request.draft && 'draft' || 'runner' }}"
              "   # a light run of a draft never has the name of the required check\n")
DRAFT_ON = ("on:\n  # ready_for_review: a draft runs the light checks only (draft_fast); marking it ready runs the full checks.\n"
            "  pull_request:\n    types: [opened, synchronize, reopened, ready_for_review]\n  workflow_dispatch:\n")


def lanes(text, name):
    """Give a caller of local-checks the permissions of the kit's template, and a caller that runs on pull requests also the draft lane.

    Args:
        text: the text of the caller file.
        name: its name for the messages.

    Returns:
        The new text. A caller of no test workflow stays as it is. The draft lane comes as a whole or not at all.
    """
    kind = next((k for k in ("local-checks", "ps51") if f"/workflows/reusable-{k}.yml@" in text), "")
    if not kind:
        return text
    copy = f"copy it from the kit's docs/templates/workflows/{kind}.yml"
    if kind == "local-checks":
        now = PERM.search(text)
        have = [p.strip() for p in now.group(1).split(",") if p.strip()] if now else []
        want = have + [f"{p}: read" for p in ASKS if p not in {h.split(":")[0] for h in have}]
        if not now or re.search(r"(?m)^ +permissions:", text):   # GitHub would start no job, and nothing would say why
            raise SystemExit(f"pins: {name}: permissions not placed (one line at the top of the file, none in a job); {copy}")
        text = PERM.sub("permissions: { " + ", ".join(want) + " }", text, count=1)
    if not re.search(r"(?m)^(on: \[pull_request|  pull_request:)", text):   # main-checks.yml runs by the clock: no draft there
        return text
    new = text
    for part, has, pat, put in (
            ("the triggers", "ready_for_review]", r"(?m)^on: \[pull_request, workflow_dispatch\]\n", DRAFT_ON),
            ("the job name", "&& 'draft' || 'runner'", r"(?m)(?<=^  runner:\n)(?=    uses:)", DRAFT_NAME),
            ("draft_fast", "draft_fast: true", r"(?m)^ +draft_fast:[^\n]*\n|(?<=\n)(?= +runs_on: )(?![\s\S]*\n +draft_fast:)", "      draft_fast: true\n")):
        if has in new:
            continue
        done = re.sub(pat, lambda _m, t=put: t, new, count=1)
        if done == new:
            print(f"pins: {name}: no draft lane, {part} not placed; {copy}")
            return text
        new = done
    return new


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
        use = "    uses: rhope-ops/archimedes_lever/.github/workflows/reusable-%s.yml@v3.3\n"
        old = ("on: [pull_request, workflow_dispatch]\npermissions: { contents: read }\njobs:\n  runner:\n" + use % "ps51" +
               "    with:\n      runs_on: x\n      ps_paths: y\n")
        (r / ".check.lock").write_text(json.dumps({"version": "3.3.0"}))
        (r / ".github/workflows/a.yml").write_text(old.replace("@v3.3", "@v3.1"))
        move(r)
        t = (r / ".github/workflows/a.yml").read_text()
        new = (DRAFT_ON + "permissions: { contents: read }\njobs:\n  runner:\n" + DRAFT_NAME + use % "ps51" +
               "    with:\n      draft_fast: true\n      runs_on: x\n      ps_paths: y\n")
        off = old.replace("      ps_paths", "      draft_fast: false\n      ps_paths")
        clock = "on:\n  schedule:\n    - cron: x\npermissions: { contents: read, issues: write }\n" + use % "ps51" + use % "local-checks"
        ok = ok and move(r) == [] and t == new
        ok = ok and lanes(off, "off") == new.replace("      draft_fast: true\n", "").replace("      ps_paths", "      draft_fast: true\n      ps_paths")
        ok = ok and lanes(clock, "c") == clock.replace("issues: write", "issues: write, pull-requests: read, actions: read")
        odd = old.replace("  runner:\n", "  runner:\n    name: x\n")   # a caller with its own job name stays as it is
        ok = ok and lanes(odd, "odd") == odd
        try:
            lanes(clock + "    permissions: { contents: read }\n", "job")
            ok = False
        except SystemExit as stop:
            ok = ok and "none in a job" in str(stop)
    print("MOVE KIT PINS TEST PASS" if ok else "MOVE KIT PINS TEST FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(selftest())
    move(sys.argv[1] if len(sys.argv) > 1 else ".")
