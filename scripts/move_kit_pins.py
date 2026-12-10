#!/usr/bin/env python3
"""Move an app's kit workflow pins to the minor tag of its synced kit.

Run in an app folder after `sync_baseline.py --apply`. It reads the version from `.check.lock` and rewrites each
`uses: rhope-ops/archimedes_lever/.github/workflows/<file>@<ref>` line in `.github/workflows/*.y*ml` to `@vX.Y`.
Other `uses:` lines stay. Prints one line per changed file.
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


def move(folder):
    """Rewrite the kit pins of one app folder; return the list of changed file paths."""
    root = pathlib.Path(folder)
    ver = json.loads((root / ".check.lock").read_text(encoding="utf-8")).get("version", "")
    want = "v" + ".".join(ver.split(".")[:2]) if ver else ""
    changed = []
    for f in sorted((root / ".github/workflows").glob("*.y*ml")) if want else []:
        t = f.read_text(encoding="utf-8")
        u = PAT.sub(lambda m: m.group(1) + "@" + want, t)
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
        ok = (changed == [".github/workflows/a.yml"] and t.count("@v1.15") == 2 and "actions/checkout@v4" in t)
    print("MOVE KIT PINS TEST PASS" if ok else "MOVE KIT PINS TEST FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(selftest())
    move(sys.argv[1] if len(sys.argv) > 1 else ".")
