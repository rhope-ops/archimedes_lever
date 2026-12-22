#!/usr/bin/env python3
"""Compare the skills that exist in two places: the kit (.claude/skills/) and the archimedes-skills plugin (kit only).

Usage:
    python3 scripts/plugin_skills.py --plugin DIR            show what changed in each copy since the last compare
    python3 scripts/plugin_skills.py --plugin DIR --record   the same, then write the record (run it after you copied each fix)
    python3 scripts/plugin_skills.py --test                  self-test
DIR is a clone of rhope-ops/archimedes_plugins. The six skills: PLUGIN_SKILLS in scripts/sync_baseline.py. The two bodies are
not equal on purpose (the plugin names no kit script), so the record holds the Git tree id of each copy at the last compare.
Outputs: the diff of each copy that changed (with no record: the diff between the two copies), then one result line; exit 0,
or 1 when a skill or a clone is missing or has uncommitted changes. `findings` gives scripts/release_guard.py --tag its lines:
a release stops when a kit copy is not the one of the last compare.
Prevents: a fix in one copy of a skill that never reaches the other copy.
Network: none.
Writes: docs/releases/plugin-skills.json, only with --record (the self-test: temporary folders).
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
RECORD = "docs/releases/plugin-skills.json"
KIT, PLUGIN = ".claude/skills", "archimedes-skills/skills"


def skill_names():
    """The names of the skills that both places have (scripts/sync_baseline.py is their one home)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from sync_baseline import PLUGIN_SKILLS
    return PLUGIN_SKILLS


def git(root, *args):
    """Run git in root; return its output, or "" on an error."""
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def findings(root, commit, names=None):
    """The refusals for a release of commit; an empty list when each kit copy is the one of the last compare.
    Args:
        root: the kit repo.
        commit: the commit to release.
        names: the skill names (None: PLUGIN_SKILLS).
    Returns:
        A list of texts.
    """
    trees = {n: git(root, "rev-parse", "-q", "--verify", f"{commit}:{KIT}/{n}") for n in names or skill_names()}
    if not any(trees.values()):
        return []   # not the kit
    how = "run python3 scripts/plugin_skills.py --plugin DIR, copy each fix to the other place, then run it with --record"
    try:
        rec = json.loads(git(root, "show", f"{commit}:{RECORD}"))["skills"]
        old = [n for n in trees if not trees[n] or rec[n]["kit"] != trees[n]]
    except (ValueError, KeyError, TypeError):
        return [f"plugin skills: {RECORD} is missing or not valid: {how}"]
    return [f"plugin skills: changed since the last compare with the plugin: {', '.join(old)}: {how}"] if old else []


def compare(root, plugin, record, names=None):
    """Show what changed in each copy; with record, write the record.

    Args:
        root: the kit repo.
        plugin: the clone of the plugin repo.
        record: True to write RECORD.
        names: the skill names (None: PLUGIN_SKILLS).

    Returns:
        The exit code: 0 done, 1 a copy or a clone is missing.
    """
    names = names or skill_names()
    for place, folder in ((root, KIT), (plugin, PLUGIN)):
        if not git(place, "rev-parse", "HEAD") or git(place, "status", "--porcelain", "--", folder):
            print(f"FAIL  {place}: not a Git clone, or {folder} has uncommitted changes")
            return 1
    try:
        last = json.loads((root / RECORD).read_text(encoding="utf-8"))["skills"]
    except (OSError, ValueError, KeyError):
        last = {}
    now, changed = {}, 0
    for n in names:
        now[n] = {"kit": git(root, "rev-parse", "-q", "--verify", f"HEAD:{KIT}/{n}"),
                  "plugin": git(plugin, "rev-parse", "-q", "--verify", f"HEAD:{PLUGIN}/{n}")}
        if not all(now[n].values()):
            print(f"FAIL  the skill {n} is missing in the {'plugin' if now[n]['kit'] else 'kit'}")
            return 1
        was = last.get(n)
        for side, place in (("kit", root), ("plugin", plugin)):
            if was and was.get(side) != now[n][side]:
                changed += 1
                print(f"== {n}: the {side} copy changed since the last compare")
                print(git(place, "diff", str(was.get(side)), now[n][side]) or "(the old text is not in this clone: fetch the full history)")
        if not was:
            changed += 1
            print(f"== {n}: never compared; the kit copy (-) and the plugin copy (+)")
            print(subprocess.run(["git", "diff", "--no-index", str(root / KIT / n), str(plugin / PLUGIN / n)], capture_output=True,
                                 text=True, encoding="utf-8", errors="replace").stdout)
    if record:
        (root / RECORD).parent.mkdir(parents=True, exist_ok=True)
        (root / RECORD).write_text(json.dumps({"plugin_commit": git(plugin, "rev-parse", "HEAD"), "skills": now}, indent=1) + "\n", encoding="utf-8")
    print(f"PLUGIN SKILLS: {changed} copies to look at" + (f"; {RECORD} is written" if record else ""))
    return 0


def self_test():
    """Plant a change in each copy and see it.

    Returns:
        The exit code: 0 pass, 1 fail.
    """
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        os.environ.pop(name, None)   # with the variables of a Git hook, the test repo below is the real repo
    failed = []

    def ok(label, good):
        """Record one result."""
        print(("ok    " if good else "FAIL  ") + label)
        if not good:
            failed.append(label)

    with tempfile.TemporaryDirectory() as d:
        kit, plugin, one = pathlib.Path(d, "kit"), pathlib.Path(d, "plugin"), ("audit",)

        def save(place, rel, text):
            """Write one file and commit it."""
            (place / rel).parent.mkdir(parents=True, exist_ok=True)
            (place / rel).write_text(text, encoding="utf-8")
            for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "x"]):
                subprocess.run(["git", "-C", str(place), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                                *args], check=True, capture_output=True)

        save(kit, "x.md", "x\n")
        ok("a repo with none of the skills has no finding", findings(kit, "HEAD", one) == [])
        save(kit, f"{KIT}/audit/SKILL.md", "kit\n")
        ok("no plugin clone fails", compare(kit, plugin, True, one) == 1)
        save(plugin, f"{PLUGIN}/audit/SKILL.md", "plugin\n")
        ok("no record stops a release", "missing" in "".join(findings(kit, "HEAD", one)))
        ok("a compare without --record writes nothing", compare(kit, plugin, False, one) == 0 and not (kit / RECORD).exists())
        ok("a compare with --record passes", compare(kit, plugin, True, one) == 0)
        save(kit, "y.md", "y\n")
        ok("after the compare a release passes", findings(kit, "HEAD", one) == [])
        save(kit, f"{KIT}/audit/SKILL.md", "kit 2\n")
        ok("a changed kit copy stops a release", "audit" in "".join(findings(kit, "HEAD", one)))
        (kit / KIT / "audit/SKILL.md").write_text("kit 3\n")
        ok("uncommitted text fails", compare(kit, plugin, True, one) == 1)
        save(kit, RECORD, "{}")
        ok("a record with no skills stops a release", "not valid" in "".join(findings(kit, "HEAD", one)))
    print("PLUGIN SKILLS TEST " + (f"FAIL: {len(failed)}" if failed else "PASS"))
    return 1 if failed else 0


def main():
    """Read the command line.

    Returns:
        The exit code.
    """
    ap = argparse.ArgumentParser(description="Compare the skills of the kit with those of the plugin.")
    ap.add_argument("--plugin", type=pathlib.Path, help="a clone of rhope-ops/archimedes_plugins")
    ap.add_argument("--record", action="store_true", help="write the record after the compare")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    args = ap.parse_args()
    if args.test:
        return self_test()
    if not args.plugin:
        ap.error("--plugin DIR is needed")
    return compare(ROOT, args.plugin.resolve(), args.record)


if __name__ == "__main__":
    sys.exit(main())
