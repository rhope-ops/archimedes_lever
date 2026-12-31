#!/usr/bin/env python3
"""Sync a project repo to the current kit baseline (the repo that kit.config.json "kit_url" names).

Prevents: a project that drifts from the kit: an old copy of a kit file, a missing kit lock, and a docs/DECISIONS.md with no
approval-quote marker (so the T6 check would read every old row).

Run it from inside the project repo:
    python3 scripts/sync_baseline.py            # dry run: show the diff, write nothing
    python3 scripts/sync_baseline.py --apply    # write the files (commit them yourself)

Options:
    --baseline PATH_OR_URL   Baseline repo (default: "kit_url" in kit.config.json, read by scripts/kit_config.py)
    --name, --repo, --purpose   Header values, needed only when the project AGENTS.md has none.
    --timezone ZONE          IANA time zone for project log times, needed only when the project AGENTS.md has no
                             "- Time zone:" line (projects synced before 2026-11-11 have none).
    --owner NAME             Name agents use for the decider (default: the project's "- Owner:" line, else "the Administrator").
                             A public repo sets a role, for example --owner "the administrator", so no real name is synced in.
    --tier starter|full      Kit tier (default: the project's "- Tier:" line, else "full", the only tier before 2026-11-13).
                             --tier full on a starter project adds the advanced parts (ADVANCED_FILES below, and a new
                             docs/LOG.md unless Project rules name a project log place).
                             --tier starter on a full project keeps the advanced files and lists them for you to delete.
    --set-tier starter|full  Bootstrap only: apply the tier to THIS repo in place (AGENTS.md blocks; in starter, delete
                             ADVANCED_FILES). No baseline, no diff.

Tiers (the Administrator, 2026-11-13): a starter project has the core rules, hooks and checks only. AGENTS.md marks text
for one tier with lines "<!-- full -->" ... "<!-- /full -->" and "<!-- starter -->" ... "<!-- /starter -->";
apply_tier() keeps the blocks for the project's tier and drops the marker lines.

Before it writes (also in a dry run), it compares the kit files it would write with the project's .check.lock. When one differs from its lock hash, is an
override, or is not in the lock and differs from the kit's file, it writes nothing, names the files and exits 2, with the way forward
for each (a PROJECT.md beside a kit skill, AGENTS.md "Project rules", scripts/check.local.sh or .check, or the kit). With no .check.lock,
an unreadable one, or a missing kit file, it does not stop.

What it changes:
    AGENTS.md              Baseline text above "## Project rules", with this project's header values.
                           Keeps this project's "## Commands" section and everything from "## Project rules" on.
                           An AGENTS.md without the baseline layout goes under "## Project rules" as it is.
    CLAUDE.md              Adds "@AGENTS.md" at the top if it is missing. Keeps the rest.
    scripts/session_checkin.sh, scripts/checkin_clones.sh, scripts/stop_check.py, scripts/worker_guard.py,
    .claude/skills/ (every kit skill), scripts/check_instructions.py, scripts/check_instructions_test.py,
    .claude/agents/worker.md, reviewer.md, cross-lab-reviewer.md, nipr-auditor.md, ps51-tester.md, verifier.md
                           Replaced with the baseline copies.
    docs/FIRST_USE.md      Added when missing on a first sync (no .check.lock yet); a synced project that deleted it
                           keeps it deleted. A project may tune it (it holds the denylist places that the
                           session-start check names), so a copy the project changed is kept, with one line that
                           says it differs and how to compare. A copy that is byte for byte an earlier kit version
                           of the file was never tuned: it is replaced. This needs the baseline's git history; with
                           a baseline folder that is no git repo, a copy that differs is kept.
    scripts/log_check.py, scripts/timeline.py, scripts/fleet_harvest.py, scripts/fleet_harvest_test.py,
    scripts/check_content*.py, scripts/first_use_check.py, scripts/check.sh, scripts/bloat_check.py,
    scripts/bloat_check_test.py, scripts/code_standard*.py, docs/code-standard.md, scripts/git-hooks/pre-push,
    .claude/rule-tests.md
                           Replaced with the baseline copies. A starter project gets none of ADVANCED_FILES. (.check is not copied: a project opts in itself.)
    .claude/settings.json  The kit's deny rules first (scripts/check_blocks.py), the kit's hook entries first in each
                           event (an older copy of a kit hook is replaced), and the baseline "sandbox" block when the
                           project has none. Keeps the project's own deny rules, hooks and all other settings.
    .check.lock            The kit lock: the kit version and commit, and a hash of each kit file and of the kit
                           sections of AGENTS.md (scripts/check_lock.py; scripts/check.sh fails on a difference).
    .gitignore             Adds the baseline lines. Keeps all other lines.
    docs/LOG.md            An Arcs table with the old columns (Arc | Span | Summary | Outcome) gets the story columns
                           Problem, Turning point and Lesson, each "-" (.claude/skills/project-log/SKILL.md). Rows are kept.
    docs/archimedes_lever-LICENSE.txt   The kit's license (MIT), which covers the copied files.
    Owner name             In baseline text only (AGENTS.md above "## Project rules" and the copied files, not this
                           script), "the Administrator" becomes the project owner ("The Administrator" becomes the Administrator with a capital
                           first letter). Project text is never renamed. A private repo may keep a real name
                           (--owner NAME); a public repo uses a role. Owner: letters, digits, space . _ , ( ) -
    docs/DECISIONS.md      In a full project: the line `<!-- approval-quote-exempt-from: TEXT -->` above the Decisions table when it
                           is missing (TEXT: the Decision cell of the newest row), so the T6 check reads only new rows; with no '## Decisions'
                           heading, above the first table whose columns start Date | Decision | By or Date | Scope | Decision. Nothing else.
What it never changes: README.md, docs/ (except docs/FIRST_USE.md and docs/DECISIONS.md as said above, docs/code-standard.md and the kit
license), .check and all other files. A project's own code lives in its own files (scripts/check.local.sh,
scripts/check_content_local.py, scripts/check_instructions_local.py, scripts/code_standard_gate.py), which a sync
never touches.
Standard library only. Needs git.
Network: the baseline repo, only when --baseline is a URL (one git clone); none for a local folder.
Writes: with --apply, the kit files of the project and its kit lock .check.lock (the list: "What it changes" above); without it, nothing.
Credentials: none itself; a clone uses the credentials git already has.
"""
import argparse
import difflib
import itertools
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_blocks  # noqa: E402,F401 - the deny rules and the placeholder pattern
import check_lock  # noqa: E402 - the kit lock that a sync writes into the project
from check_settings import dod_security, nipr_safe  # noqa: E402 - scripts/check_settings.py: the one reader of `dod-security:` and `nipr-safe:`
import kit_config  # noqa: E402 - scripts/kit_config.py: the one home of the kit addresses (kit.config.json)
from sync_merge import REPLACED_HOOKS, changed_matchers, die, merge_lines, merge_settings, migrate_arcs  # noqa: E402,F401 - scripts/sync_merge.py
from sync_merge import (apply_dod, apply_tier, find_heading, header_short_name, header_timezone, header_tier,  # noqa: E402,F401
                        header_values, headings, section, valid_timezone)  # the AGENTS.md header helpers (drift.py reads them here)

DEFAULT_BASELINE = kit_config.value("kit_url")  # None when kit.config.json is missing: parse_args stops
RULES_HEADING = "## Project rules"
COMMANDS_HEADING = "## Commands"
COPY_FILES = [  # one path on each line, sorted: two branches that each add a path touch different lines
    ".agents/hooks.json",
    ".agents/rules/git-and-prs.md",
    ".agents/rules/powershell-dod365.md",
    ".agents/rules/security-and-pii.md",
    ".agents/rules/ui-and-html.md",
    ".agents/rules/usage-log.md",
    ".claude/agents/cross-lab-reviewer.md",
    ".claude/agents/nipr-auditor.md",
    ".claude/agents/ps51-tester.md",
    ".claude/agents/reviewer.md",
    ".claude/agents/verifier.md",
    ".claude/agents/worker.md",
    ".claude/skills/app-ui/SKILL.md",
    ".claude/skills/audit/SKILL.md",
    ".claude/skills/audit/full-audit.md",
    ".claude/skills/cleanroom/SKILL.md",
    ".claude/skills/data-change/SKILL.md",
    ".claude/skills/delegate/SKILL.md",
    ".claude/skills/deliver/SKILL.md",
    ".claude/skills/deliver/identity.md",
    ".claude/skills/handoff/SKILL.md",
    ".claude/skills/instructions/SKILL.md",
    ".claude/skills/kit-update/SKILL.md",
    ".claude/skills/personal-data/SKILL.md",
    ".claude/skills/project-log/SKILL.md",
    ".claude/skills/round/SKILL.md",
    ".claude/skills/verify/SKILL.md",
    ".claude/skills/verify/measure.mjs",
    ".github/pull_request_template.md",
    ".github/workflows/branch-cleanup.yml",
    ".github/workflows/check.yml",
    ".github/workflows/reusable-branch-cleanup.yml",   # branch-cleanup.yml calls it by a local path
    "PSScriptAnalyzerSettings.psd1",
    "docs/code-standard.md",
    "docs/rules/powershell-tests.md",
    "docs/rules/python.md",
    "docs/rules/rounds.md",
    "docs/standards/fleet-modules.md",
    "ruff.toml",
    "scripts/ag_setup.sh",
    "scripts/agy_pretool_guard.py",
    "scripts/agy_stop_guard.py",
    "scripts/Find-PnPCallFault.ps1",
    "scripts/anax_stub.py",
    "scripts/anax_warm.py",
    "scripts/check.sh",
    "scripts/check_blocks.py",
    "scripts/check_built_strings.py",
    "scripts/check_content.py",
    "scripts/check_content_scan.py",
    "scripts/check_docs.py",
    "scripts/check_fleet_reuse.py",
    "scripts/check_instructions.py",
    "scripts/check_lock.py",
    "scripts/check_ps51_types.py",
    "scripts/check_round.py",
    "scripts/check_settings.py",
    "scripts/check_tutorial.py",
    "scripts/code_standard.py",
    "scripts/first_use_check.py",
    "scripts/fleet_guard.py",
    "scripts/fleet_guard_test.py",
    "scripts/git-hooks/pre-commit",
    "scripts/git-hooks/pre-push",
    "scripts/guard_bypass_corpus.json",
    "scripts/kit",
    "scripts/log_check.py",
    "scripts/manifest-requirements.txt",
    "scripts/nipr_guard.py",
    "scripts/plain_text.py",
    "scripts/play_tutorial.py",
    "scripts/playwright-requirements.txt",
    "scripts/pnp-1.12.0.json",
    "scripts/pr_guard.py",
    "scripts/ps51_suites.py",
    "scripts/ps_lint.sh",
    "scripts/preview_guard.py",
    "scripts/deliver_gate.py",
    "scripts/readme_script_check.py",
    "scripts/schima_stub.py",
    "scripts/checkin_clones.sh",
    "scripts/session_checkin.sh",
    "scripts/skill_slice_guard.py",
    "scripts/stop_check.py",
    "scripts/tile_check.py",
    "scripts/toolchain_check.py",
    "scripts/worker_guard.py",
    "scripts/workflow_check.py",
    "scripts/writer_check.sh",
    "toolchain.json",
]
# A file a project may tune: added when missing, replaced when the project's copy is an earlier kit version, else kept
# (copy_state). (The kit's agent files are kit files since 2026-11-18: an old copy can restate a rule; a project adds
# an agent of its own under its own name.)
COPY_IF_MISSING = ["docs/FIRST_USE.md"]
# The DoD group (fleet v2 DEC 4): only when the project's .check has `dod-security: on`; added when missing, replaced when
# the copy is an earlier kit version, else kept (never in the kit lock: a project tunes its own scan paths).
DOD_FILES = ["SECURITY.md", ".github/dependabot.yml", ".github/workflows/security.yml"]
COPY_NOTES = []  # one line for each COPY_IF_MISSING or DOD_FILES file that a sync replaces or keeps (main() prints them)
BASELINE_OWNER = "the Administrator"  # role word in baseline text; no real name lives in the baseline
# Never rename the Administrator inside this script: it holds BASELINE_OWNER as a literal.
# first_use_check.py and docs/FIRST_USE.md use "the Administrator" as an answer option and a role: keep them as written
# (bootstrap.sh skips them too).


# Advanced parts: a starter project has none of these (one list for bootstrap, sync and drift).
ADVANCED_FILES = [  # one path on each line, sorted (see COPY_FILES)
    ".claude/agents/worker.md",
    ".claude/skills/audit/SKILL.md",
    ".claude/skills/audit/full-audit.md",
    ".claude/skills/cleanroom/SKILL.md",
    ".claude/skills/delegate/SKILL.md",
    ".claude/skills/project-log/SKILL.md",
    ".claude/skills/round/SKILL.md",
    "docs/LOG.md",
    "scripts/log_check.py",
]
# Moved or renamed in the kit (to .claude/skills/ on 2026-11-16; the guard to check_content on 2026-11-18; run-verify
# and ui-verify merged into verify, and port renamed kit-update, on 2026-11-18; efficiency merged into audit in
# kit 6.0.0; D4 removals in kit-v1.0.0): a project synced before then still
# has the old copies.
# Moved to Anax and kept by Anax at the same path (Anax scripts/engine_files.py APP_HTML): an old copy is a leftover in an
# app, but in the Anax repo it is the canonical file, so a sync of ENGINE_REPO does not name it (report_leftovers).
ENGINE_REPO = "rhope-ops/anax"
ENGINE_MOVED_FILES = (
    # kit v2.2.0 (UI move item 3): Anax engine-v88 locks these; an app's check.sh runs the locked copies. The kit keeps
    # its own copies for its kit-only tools (new_app.py, drift.py, fulcrum_palette.py) and its own checks.
    "docs/brand/tiles.json",
    "docs/brand/usaf.css",
    "docs/brand/usaf.json",
    "docs/templates/TEAMS_CARD.md",
    "scripts/build_teams_card.py",
    "scripts/usaf_palette.py",
    "docs/standards/app-layout-rules.md",
    "docs/standards/app-ui-standard.md",
    "docs/standards/ui-before-after.md",  # kit v2.2.0 (UI move)
    *(f"docs/templates/app-shell/{n}" for n in ("palette.css", "shell-chrome.html", "shell-option-c.css", "shell-runtime.js",
                                                 "zip-store.js")),
)
MOVED_FILES = [  # one path on each line, sorted (see COPY_FILES)
    ".agents/rules/token-log.md",
    ".claude/bloat-audit.md",
    ".claude/orchestration.md",
    ".claude/project-log.md",
    ".claude/rule-tests.md",
    ".claude/skills/efficiency/SKILL.md",
    ".claude/skills/port/SKILL.md",
    ".claude/skills/rule-change/SKILL.md",
    ".claude/skills/run-verify/SKILL.md",
    ".claude/skills/ui-verify/SKILL.md",
    ".claude/skills/ui-verify/measure.mjs",
    ".github/workflows/pii-guard.yml",
    ".github/workflows/review-record.yml",
    ".pylintrc",
    "GEMINI.md",
    # Fulcrum retired from the apps and Anax (the Administrator, 2026-12-17): the kit keeps its own copies for its site
    # (build_site.py), social preview cards (social_preview.py) and fulcrum_palette.py; a project deletes its old copies.
    "docs/brand/fulcrum.css",
    "docs/brand/fulcrum.json",
    "docs/brand/shell-v2-spec.html",
    "docs/brand/shell-v2.css",
    # Kit 2c (plan 2026-12-10 Phase 2c): the app shell, the page assembler and the UI checks moved to Anax (engine-v86);
    # an app runs them through scripts/anax_stub.py html and ui. The UI standards moved to Anax too (Option 3, 2026-12-16):
    # apps read them from Anax (anax.lock.json) and delete their old kit-synced copies by hand; Anax keeps its canonical copies.
    *ENGINE_MOVED_FILES,
    *(f"scripts/{n}" for n in ("build_app_html.py", "check_app_layout.py", "check_app_layout_probe.js", "check_app_playwright.py",
                               "check_app_playwright_probe.js", "check_app_ui.py", "ui_shots.py")),
    "scripts/bloat_check.py",
    "scripts/build_fleet_preview.py",
    "scripts/check_review_record.py",
    "scripts/fulcrum_tokens.py",  # renamed to fulcrum_palette.py in 11.0.0
    "scripts/pii_guard.py",
    "scripts/pii_guard_hook.py",
    "scripts/pii_guard_scan.py",
    "scripts/pii_guard_test.py",
    # Kit 16.0.0 (DEC-LINES): merged into their parent module; a sync removes the old shards.
    *(f"scripts/{n}.py" for n in (
                   "bloat_check_files", "bloat_check_rules", "bloat_check_skills", "bloat_check_timing", "bloat_check_test_rules",
                   "build_site_html", "check_content_finders", "check_content_hook", "check_content_scan_settings",
                   "check_content_scan_words", "check_content_test_blocks", "check_content_test_cli", "check_content_test_local",
                   "check_instructions_steps", "check_settings_read", "code_standard_docs", "code_standard_parse",
                   "code_standard_ratchet", "code_standard_rules", "code_standard_strict", "code_standard_strict_test",
                   "code_standard_test_docs", "code_standard_test_gate", "fleet_harvest_parse", "log_check_plan",
                   "worker_guard_scan")),
]
# Kit-only scripts that a project must not keep (Kit v24.0.0 DEC 1a: kit self-tests and kit-only utilities stay in the kit):
# bootstrap deletes them, and a sync never copies them and names a leftover copy for deletion by hand.
KIT_ONLY_FILES = [  # one path on each line, sorted (see COPY_FILES)
    "scripts/agy_pretool_guard_test.py",
    "scripts/agy_stop_guard_test.py",
    "scripts/build_site.py",
    "scripts/build_teams_card_test.py",
    "scripts/check_content_test.py",
    "scripts/check_instructions_test.py",
    "scripts/check_settings_test.py",
    "scripts/check_sh_test.sh",
    "scripts/code_standard_test.py",
    "scripts/deliver.py",
    "scripts/deliver_test.py",
    "scripts/fleet_harvest.py",
    "scripts/fleet_harvest_test.py",
    "scripts/fulcrum_palette.py",
    "scripts/guard_exit_test.py",
    "scripts/merge_rows.py",
    "scripts/merge_rows_test.py",
    "scripts/new_app.py",
    "scripts/preview_guard_test.py",
    "scripts/plain_text_test.py",
    "scripts/plugin_skills.py",
    "scripts/release_guard.py",
    "scripts/release_smoke.py",
    "scripts/skill_slice_guard_test.py",
    "scripts/skill_use.py",
    "scripts/stage_teams_bundles.py",
    "scripts/synced_hooks_test.py",
    "scripts/timeline.py",
    "scripts/worker_guard_scan_samples.json",
]
TIERS = ("starter", "full")
# The skills that the archimedes-skills plugin (rhope-ops/archimedes_plugins) also ships. A project whose lock says
# "skills_mode": "plugin" gets these from the plugin, so the sync leaves them out; every other kit skill (deliver,
# app-ui, round, verify and the rest) the plugin does not have, so the sync still copies it (P2.4 item 2, 2026-12-14).
PLUGIN_SKILLS = ("audit", "cleanroom", "data-change", "delegate", "handoff", "instructions")


def plugin_skill(rel):
    """True when rel is a file of a skill that the plugin ships (PLUGIN_SKILLS).

    Args:
        rel: a kit path, for example ".claude/skills/delegate/SKILL.md".
    """
    return any(rel.startswith(f".claude/skills/{name}/") for name in PLUGIN_SKILLS)


NO_OWNER_RENAME = {
    "scripts/sync_baseline.py",
    "scripts/first_use_check.py",
    "docs/FIRST_USE.md",
}
OWNER_RE = r"[A-Za-z0-9 ._,()-]+"  # safe inside Python strings, JSON and Markdown


def git(*args, cwd=None):
    """Run git and return its stripped stdout; raise on failure."""
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def get_baseline(src, tmp):
    """The baseline folder: `src` itself when it is a folder, else a clone of it in `tmp` (with its history: an older
    kit copy of a file is known by it, copy_state).

    Args:
        src: a baseline folder or a git URL.
        tmp: a temporary folder to clone into.
    Returns:
        The path of the baseline folder.
    """
    path = Path(src)
    if path.is_dir():
        return path.resolve()
    dest = Path(tmp) / "baseline"
    try:
        git("clone", "--quiet", src, str(dest))
    except subprocess.CalledProcessError as e:
        die(f"cannot clone baseline {src}: {e.stderr.strip()}")
    return dest


def kit_history(base, rel):
    """The earlier versions of a baseline file, from the baseline's git history.

    Args:
        base: the baseline folder.
        rel: the file's path in it.

    Returns:
        A list of the file's bytes at each commit that changed it, newest first; None when the baseline folder is
        not the top of a git repo (no history to read).
    """
    try:
        if Path(git("rev-parse", "--show-toplevel", cwd=base)).resolve() != Path(base).resolve():
            return None
        shas = git("log", "--format=%H", "--", rel, cwd=base).split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    shown = [subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=base, capture_output=True) for sha in shas]
    return [r.stdout for r in shown if r.returncode == 0]   # a commit that deleted the file has no version


def baseline_sha(base):
    """The baseline commit, marked when its folder has uncommitted changes or is not a git repo.

    Args:
        base: the baseline folder (a Path).
    Returns:
        The commit hash, with a note when the folder has uncommitted changes, or an "unknown" text.
    """
    try:
        if Path(git("rev-parse", "--show-toplevel", cwd=base)).resolve() != base.resolve():
            raise subprocess.CalledProcessError(1, "git")
        sha = git("rev-parse", "HEAD", cwd=base)
        if git("status", "--porcelain", cwd=base):
            sha += " (with uncommitted baseline changes)"
        return sha
    except subprocess.CalledProcessError:
        return "unknown (baseline folder is not a git repo)"


def log_template(base):
    """The blank project log: docs/templates/LOG.md (the kit's docs/LOG.md is its own log); older baselines: docs/LOG.md."""
    t = base / "docs/templates/LOG.md"
    return t if t.exists() else base / "docs/LOG.md"


def log_stamp(zone):
    """'YYYY-MM-DD HH:MM' now, in the project time zone (UTC when the zone database is missing)."""
    import datetime
    try:
        import zoneinfo
        tz = zoneinfo.ZoneInfo(zone)
    except Exception:
        tz = datetime.timezone.utc
    return datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M")


def header_owner(text):
    """The project's "- Owner:" value, or None."""
    owner = re.search(r"^- Owner: (.+?)\s*$", text or "", re.M)
    return owner and owner.group(1)


def show_diff(root, new):
    """Print a unified diff for each file that would change; return their paths.

    Args:
        root: the project folder.
        new: a dict of project path to the synced text.
    Returns:
        The list of paths whose text would change.
    """
    changed = []
    for rel, text in new.items():
        path = root / rel
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if old == text:
            continue
        changed.append(rel)
        sys.stdout.writelines(difflib.unified_diff(
            old.splitlines(True), text.splitlines(True), f"a/{rel}", f"b/{rel}"))
        if not text.endswith("\n"):
            print()
    return changed


def dod_files(base, root, rels):
    """The DoD group a sync writes (fleet v2 DEC 4), when the project's .check has `dod-security: on` (read by
    scripts/build_site.py dod_security, the one reader of that key): each file of rels the project lacks, and each
    copy that is byte-identical to an earlier kit version of that file (so a kit fix reaches it). A copy the project
    changed is kept, with a note that names it.

    Args:
        base: the baseline folder.
        root: the project folder.
        rels: the DoD file paths (sync_baseline.DOD_FILES).
    Returns:
        (new, notes): new maps each path to write to the kit's text (empty when the key is off or missing); notes has
        one line for each copy that is replaced or kept although it differs.
    """
    new, notes = {}, []
    if not dod_security(root):
        return new, notes
    for rel in rels:
        if not (base / rel).exists():
            continue
        text, path = (base / rel).read_text(encoding="utf-8"), root / rel
        if not path.exists():
            new[rel] = text
            continue
        mine = path.read_bytes().replace(b"\r\n", b"\n")   # a Windows checkout may hold CRLF
        if mine == text.encode():
            continue
        old = kit_history(base, rel)
        if old and mine in old:
            new[rel] = text
            notes.append(f"{rel}: the project's copy is an earlier kit version that was never changed here; it is replaced.")
        else:
            why = "this project changed it" if old is not None else "the baseline folder has no git history to tell"
            notes.append(f"{rel}: kept; it differs from the kit's file ({why}). Compare it with the kit's {rel}.")
    return new, notes


def check_placeholders(root):
    """Stop when AGENTS.md, README.md or docs/*.md still holds a {{PLACEHOLDER}} (the project was never filled in)."""
    for f in [root / "AGENTS.md", root / "README.md", *sorted(root.glob("docs/*.md"))]:
        rel = f.relative_to(root)
        if f.is_file() and check_blocks.placeholders([f]):
            die(f"{rel} still has template placeholders; replace each {{{{...}}}} value by hand first")


def report_leftovers(root, tier, advanced, moved, kit_only=(), repo=None):
    """List the advanced files a starter project keeps, old copies of moved files and kit-only files, for deletion by hand.

    Args:
        root: the project folder.
        tier: the kit tier.
        advanced: the paths of the advanced files (sync_baseline.ADVANCED_FILES).
        moved: the paths that moved or were renamed in the kit (sync_baseline.MOVED_FILES).
        kit_only: the kit-only paths a project must not keep (sync_baseline.KIT_ONLY_FILES).
        repo: the project's owner/name; for ENGINE_REPO the ENGINE_MOVED_FILES are its own files, not leftovers.
    """
    unused = sorted(f for f in unused_here(root) if (root / f).exists())  # untracked copies only (unused_here)
    if unused:
        print("This repo cannot use these kit files, so the sync no longer writes or locks them; delete the untracked "
              f"copies (an untracked file stops the next sync): {', '.join(unused)}")
    if tier == "starter":
        extra = [f for f in advanced if (root / f).exists()]
        if extra:
            print(f"Tier starter: these advanced files are not synced; delete them by hand if you want: {', '.join(extra)}")
    old = [f for f in moved if (root / f).exists() and not (repo == ENGINE_REPO and f in ENGINE_MOVED_FILES)]
    if old:
        print(f"These files moved or were renamed in the kit; delete the old copies by hand: {', '.join(old)}")
        if any(f in ENGINE_MOVED_FILES for f in old):
            print("Do not delete before you relock: first lock the Anax engine tag that holds the UI standards "
                  "('python3 scripts/anax_stub.py lock <tag>'), then delete the old copies of the Anax files above.")
    old = [f for f in kit_only if (root / f).exists()]
    if old:
        print(f"These files are kit-only (they need the sync tools); delete them by hand: {', '.join(old)}")
    old = [f for f in (".pii-guard", ".code-standard.json", ".bloat-audit.json") if (root / f).exists()]
    if old:
        print(f"Old settings files ({', '.join(old)}): write their settings as lines in .check and their state in "
              ".check.state.json, then delete them (docs/check-config-schema.md in the kit).")


def write_files(base, root, new, changed, kit_files, mode=None):
    """Write the changed files (with the baseline's file mode for scripts); stop when the project is not committed.

    Args:
        base: the baseline folder.
        root: the project folder.
        new: a dict of project path to the synced text.
        changed: the paths to write.
        kit_files: the paths the kit lock covers (sync_baseline.COPY_FILES).
        mode: optional delivery mode override ("cached" or "vendored").
    """
    if git("status", "--porcelain", cwd=root):
        die("the project has uncommitted changes; commit them first")
    for rel in changed:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new[rel], encoding="utf-8", newline="\n")
        if rel.endswith((".sh", ".py")) or rel.startswith("scripts/git-hooks/") or rel == "scripts/kit":
            shutil.copymode(base / rel, path) if (base / rel).exists() else None
    version = write_lock(base, root, new, kit_files, mode=mode)
    print(f"Written, with the kit lock {check_lock.LOCK} (kit version {version}). Review with 'git diff', then commit and push.")


def write_lock(base, root, files, kit_files, commit=None, mode=None):
    """Write the kit lock of the project for the kit files among `files`; return the kit version.

    Args:
        base: the baseline folder.
        root: the project folder.
        files: the paths a sync wrote or planned.
        kit_files: the paths the kit lock covers (sync_baseline.COPY_FILES).
        commit: the kit commit to record; None: the baseline's HEAD (a sync).
        mode: optional delivery mode override ("cached" or "vendored").

    Returns:
        The kit version that the lock records.
    """
    version = (base / "KIT_VERSION").read_text(encoding="utf-8").strip() if (base / "KIT_VERSION").exists() else "unknown"
    try:
        prev = check_lock.load(root) or {}
    except ValueError:
        prev = {}
    eff_mode = None if mode == "vendored" else (mode or prev.get("mode"))
    skills_mode = prev.get("skills_mode")
    kit_url = kit_config.value("kit_url") or prev.get("kit_url")
    kept = kept_overrides(root)
    data = check_lock.build(root, [r for r in files if r in kit_files and r not in kept], version,
                            commit or baseline_sha(base).split()[0], overrides=kept,
                            kit_url=kit_url, mode=eff_mode, skills_mode=skills_mode)
    data["files"].update(kept)
    if eff_mode == "cached":
        for rel in kit_files:
            if rel.startswith("scripts/") and rel not in data["files"] and (base / rel).is_file():
                h = check_lock.file_hash(base, rel)
                if h:
                    data["files"][rel] = h
    check_lock.write(root, data)
    return version


def kit_commit_here(root, given=None):
    """The kit commit of a repo that bootstrap turns into a project; never the project's own commit (2026-11-30).

    Args:
        root: the repo folder.
        given: a commit named on the command line (--kit-commit), or None.

    Returns:
        The full hash of `given`, else of the branch kit-main, else "unknown" (for example
        a repo made with GitHub's "Use this template", which has no kit history; the first sync writes the kit commit).
    """
    for ref in ([given] if given else []) + ["refs/heads/kit-main"]:
        try:
            return git("rev-parse", "--verify", "-q", ref + "^{commit}", cwd=root)
        except subprocess.CalledProcessError:
            if ref == given:
                die(f"--kit-commit {given!r} is not a commit in this repo")
    return "unknown"


def unlocked_kit_files(base, root, new, owner, kit_files, copy_state):
    """The kit files this sync writes that the lock does not list and that the project already has with a project change.

    A copy that has the kit's text (line ends as read_text gives them, as the lock hash does) or is an earlier kit
    version holds no project change, so it is not listed.

    Args:
        base: the baseline folder.
        root: the project folder.
        new: a dict of project path to the synced text.
        owner: the Administrator word of this sync (sync_baseline.project_owner).
        kit_files: the paths the kit lock covers (sync_baseline.COPY_FILES).
        copy_state: the function that tells an earlier kit copy from a project change (sync_baseline.copy_state).

    Returns:
        A dict of path to the reason; empty when the project has no lock.
    """
    data = check_lock.load(root)
    if data is None:
        return {}
    found = {}
    for rel in sorted(new):
        path = root / rel
        if rel not in kit_files or rel in data["files"] or not path.is_file():
            continue
        if path.read_text(encoding="utf-8", errors="replace") == new[rel]:
            continue
        state = copy_state(base, root, rel, owner)[0]
        if state == "older":
            continue
        found[rel] = "not in the kit lock, and differs from the kit's file"
        if state == "unknown":
            found[rel] += "; the baseline has no git history, so an earlier kit copy cannot be told from a project change: " \
                          "if it is an old kit copy, delete the file and sync again"
    return found


def kept_overrides(root):
    """Return the lock overrides that a sync keeps: {path: hash} of each override (not the kit part of AGENTS.md) whose
    file is in the project unchanged since its relock. A changed override, or a lock that cannot be read, gives none.

    Args:
        root: the project folder.

    Returns:
        A dict of lock key to its locked hash.
    """
    try:
        data = check_lock.load(root) or {}
    except ValueError:
        return {}
    files = data.get("files", {})
    # A kept override is stored with its pin-free hash now (check_lock.file_hash): a lock written before 2026-12-10
    # holds the raw hash of a workflow file, and the pin move after the sync would otherwise make it "changed".
    return {rel: check_lock.file_hash(root, rel) for rel in data.get("overrides", [])
            if rel != check_lock.KIT_PART and rel in files and check_lock.matches(root, rel, files[rel])}


def stop_on_changed_kit_files(base, root, new, owner, kit_files, copy_state):
    """Stop (exit 2, nothing written) when a kit file that this sync writes differs from its hash in the kit lock
    .check.lock, is an override in it, or is not in it and holds a project change. A lock that cannot be read is
    said in one line and does not stop the sync.

    Args:
        base: the baseline folder.
        root: the project folder.
        new: a dict of project path to the synced text (the files this sync writes).
        owner: the Administrator word of this sync (sync_baseline.project_owner).
        kit_files: the paths the kit lock covers (sync_baseline.COPY_FILES).
        copy_state: the function that tells an earlier kit copy from a project change (sync_baseline.copy_state).
    """
    try:
        found = {rel: "differs from the kit lock or is an override in it" for rel in check_lock.changed(root, set(new))}
        found.update(unlocked_kit_files(base, root, new, owner, kit_files, copy_state))
    except ValueError:
        print(f"{check_lock.LOCK} could not be read: local edits to kit files were not checked.")
        return
    if found:
        rules_way = "put the project's own rules in AGENTS.md \"Project rules\", or change the text in the kit"
        skill_way = "move the project's change into a PROJECT.md beside the kit skill, or change the file in the kit"
        script_way = "move the project's change into scripts/check.local.sh or .check, or change the file in the kit"
        print(f"Sync stopped, nothing written: {len(found)} kit file(s) in this project would be overwritten:")
        for rel, why in sorted(found.items()):
            if rel == check_lock.KIT_PART:
                way = rules_way
            elif rel.startswith(".claude/skills/"):
                way = skill_way
            else:
                way = script_way
            print(f"  {rel} ({why}): {way}.")
        print("Then run the sync again.")
        sys.exit(2)


def unused_here(root):
    """Synced files this repo cannot use (plan docs/plans/2026-12-17-sync-skip-unused.md; never a guard or a hook).

    Only a file that git does not track is left out (a cached-mode repo: the kit package writes the locked scripts). A
    tracked copy stays copied and locked, so no kit file is left on disk unlocked.

    Args:
        root: the project folder.

    Returns:
        The set of paths the sync neither copies nor locks for this repo.
    """
    root = Path(root)
    out = set()
    # The Anax engine repo runs its own copies: the same test as check.sh's engine branch.
    if (root / "engine/app_html.py").is_file() and (root / "tools/check_app_ui.py").is_file():
        out |= {"scripts/anax_stub.py", "scripts/anax_warm.py"}
    if not (root / "scripts/schima.lock.json").is_file():  # no Schima lock: nothing to fetch (check.sh FAILs a lock with no stub)
        out.add("scripts/schima_stub.py")
    if out:
        try:
            tracked = set(git("ls-files", "-z", "--", *sorted(out), cwd=root).split("\0"))
        except (subprocess.CalledProcessError, OSError):
            return set()  # not a git repo or git failed: skip nothing
        out -= tracked
    return out


def tier_files(tier, root=None):
    """Files the kit copies for this tier; with root, less the files that repo cannot use (unused_here)."""
    skip = set(ADVANCED_FILES) if tier == "starter" else set()
    if root is not None:
        skip |= unused_here(root)
    return [f for f in COPY_FILES if f not in skip], [f for f in COPY_IF_MISSING if f not in skip]


def is_dod_repo(root):
    """True when the project's .check enables dod-security or nipr-safe (including via preset: dod)."""
    return dod_security(root) or nipr_safe(root)


def set_tier(root, tier):
    """Bootstrap step: apply the tier and DoD markers to this repo in place."""
    agents = root / "AGENTS.md"
    agents.write_text(apply_dod(apply_tier(agents.read_text(encoding="utf-8"), tier), is_dod_repo(root)).replace("{{TIER}}", tier))
    if tier == "starter":
        for rel in ADVANCED_FILES:
            (root / rel).unlink(missing_ok=True)
    print(f"Tier: {tier}" + (f" ({len(ADVANCED_FILES)} advanced files removed)" if tier == "starter" else ""))


def apply_owner(text, owner):
    """Replace the baseline role word (BASELINE_OWNER, and its form with a capital T) with the project owner."""
    if owner == BASELINE_OWNER:
        return text
    cap = owner[:1].upper() + owner[1:]
    # One pass with word boundaries: "the ownership" stays, and an owner that contains the role word is not re-replaced.
    word = re.escape(BASELINE_OWNER.split(" ", 1)[1])
    return re.sub(r"\b([Tt])he " + word + r"\b", lambda m: cap if m.group(1) == "T" else owner, text)


def decisions_marker(text):
    """Add the line `<!-- approval-quote-exempt-from: <newest row's Decision cell> -->` above the Decisions table when it is missing.
    Rows from the one it names down are older than the T6 check and are not checked (scripts/log_check.py).

    Args:
        text: the text of docs/DECISIONS.md.

    Returns:
        The text with the marker, or the same text when it has the marker, has no Decisions table, or the table has no row.
    """
    if re.search(r"<!--\s*approval-quote-exempt-from:", text):
        return text
    lines = text.split("\n")
    head = next((i + 1 for i, ln in enumerate(lines) if re.match(r"##\s+Decisions\s*$", ln)), None)
    table = next((i for i in range(head or len(lines), len(lines)) if lines[i].lstrip().startswith("|")), None)
    if head is None:   # no '## Decisions': the first Date | Decision | By or Date | Scope | Decision table (log_check.py)
        table = next((i for i, ln in enumerate(lines) if re.match(r"^\s*\|\s*date\s*\|\s*(?:decision\s*\|\s*by|scope\s*\|\s*decision)\s*\|",
                                                                  ln, re.I)), None)
    if table is None:
        return text
    dec = 2 if re.match(r"^\s*\|\s*date\s*\|\s*scope\s*\|", lines[table], re.I) else 1   # the Decision cell: the marker names it
    rows = list(itertools.takewhile(lambda ln: ln.lstrip().startswith("|"), lines[table + 2:]))   # table + 1: the separator row
    row = re.split(r"(?<!\\)\|", rows[0].strip().strip("|")) if rows else []
    first = row[dec].strip().replace("\\|", "|") if len(row) > dec else ""
    if not first or "-->" in first:
        return text
    return "\n".join(lines[:table] + [f"<!-- approval-quote-exempt-from: {first} -->", ""] + lines[table:])


def copy_state(base, root, rel, owner):
    """The state of a project's copy of a COPY_IF_MISSING file against the kit.

    Args:
        base: the baseline folder.
        root: the project folder.
        rel: the file's path.
        owner: the project's owner word.

    Returns:
        (state, text): text is the kit's file as a sync writes it (owner word applied), state is one of
        "missing" (the project has no copy), "same" (its copy is the kit's file), "older" (its copy is byte for byte
        an earlier kit version, with or without the Administrator word applied: never tuned), "tuned" (anything else) and
        "unknown" (it differs, and the baseline has no git history to tell an older copy from a tuned one).
    """
    text = (base / rel).read_text(encoding="utf-8")
    text = text if rel in NO_OWNER_RENAME else apply_owner(text, owner)
    path = root / rel
    if not path.exists():
        return "missing", text
    mine = path.read_bytes().replace(b"\r\n", b"\n")
    if mine == text.encode():
        return "same", text
    old = kit_history(base, rel)
    if old is None:
        return "unknown", text
    forms = set()
    for data in old:
        forms.add(data)
        forms.add(apply_owner(data.decode("utf-8", "replace"), owner).encode())   # as an earlier sync wrote it
    return ("older" if mine in forms else "tuned"), text


def plan_if_missing(base, root, rels, owner, src=None):
    """What a sync does with the files a project may tune (COPY_IF_MISSING).

    Args:
        base: the baseline folder.
        root: the project folder.
        rels: the paths to look at.
        owner: the project's owner word.
        src: the --baseline value, for the compare command (None: the baseline folder).

    Returns:
        (new, notes): new maps each path to write (missing before a first sync, or an older kit copy) to its text;
        notes has one line for each file that is replaced, kept although it differs, or kept deleted.
    """
    new, notes = {}, []
    there = Path(src).is_dir() if src else True
    kit = str(Path(src).resolve() if src and there else base) if there else "<a clone of the kit>"
    for rel in rels:
        if not (base / rel).exists():
            continue
        state, text = copy_state(base, root, rel, owner)
        if state == "missing" and (root / ".check.lock").exists():
            # A project that has a kit lock was synced before, so a missing copy was deleted on purpose: keep it deleted.
            notes.append(f"{rel}: not added; the project deleted it after an earlier sync (it has .check.lock).")
            continue
        if state in ("missing", "older"):
            new[rel] = text
        if state == "older":
            notes.append(f"{rel}: the project's copy is an earlier kit version that was never changed here; it is replaced.")
        elif state in ("tuned", "unknown"):
            why = ("this project changed it" if state == "tuned" else
                   "the baseline folder has no git history, so an older kit copy cannot be told from a tuned one")
            notes.append(f"{rel}: kept; it differs from the kit's file ({why}). Compare: diff {kit}/{rel} {rel}")
    return new, notes


def build_agents(base_text, proj_text, args, owner, tier="full", is_dod=True):
    """The new AGENTS.md: baseline text with this project's header values, Commands section and Project rules.

    Args:
        base_text: the text of the baseline AGENTS.md.
        proj_text: the text of the project's AGENTS.md, or None when it has none.
        args: the parsed command line (--name, --repo, --purpose, --timezone, --short-name).
        owner: the Administrator word to apply.
        tier: the kit tier to apply (default "full").
        is_dod: True when the project enables dod-security or nipr-safe (default True).
    Returns:
        The text of the new AGENTS.md.
    """
    found = header_values(proj_text) if proj_text else (None, None, None)
    name = args.name or found[0]
    repo = args.repo or found[1]
    purpose = args.purpose or found[2]
    timezone = args.timezone or header_timezone(proj_text)
    missing = [k for k, v in (("--name", name), ("--repo", repo), ("--purpose", purpose), ("--timezone", timezone)) if not v]
    if missing:
        die("the project AGENTS.md header lacks a value; give " + ", ".join(missing))

    cut = find_heading(base_text, RULES_HEADING)
    if cut < 0:
        die(f"the baseline AGENTS.md has no '{RULES_HEADING}' heading")
    head = base_text[:cut]
    short = getattr(args, "short_name", None) or header_short_name(proj_text, name)  # session titles start with it
    for key, val in (("PROJECT_NAME", name), ("REPO", repo), ("PURPOSE", purpose), ("TIMEZONE", timezone), ("TIER", tier),
                     ("SHORT_NAME", short)):
        head = head.replace("{{" + key + "}}", val)
    head = apply_dod(apply_tier(head, tier), is_dod)
    if "{{OWNER}}" in head:
        head = head.replace("{{OWNER}}", BASELINE_OWNER)

    head = apply_owner(head, owner)  # baseline text only; the project's own Commands and rules stay as written

    rules_at = find_heading(proj_text, RULES_HEADING) if proj_text else -1
    legacy = proj_text is not None and rules_at < 0
    if proj_text and not legacy:
        own_commands = section(proj_text, COMMANDS_HEADING)
        base_commands = section(head, COMMANDS_HEADING)
        if own_commands and base_commands:
            if not own_commands.endswith("\n\n"):
                own_commands = own_commands.rstrip("\n") + "\n\n"
            head = head.replace(base_commands, own_commands)
        tail = proj_text[rules_at:]
    else:
        tail = RULES_HEADING + "\n\n"
        if legacy and proj_text.strip():
            tail += "<!-- Migrated from the old AGENTS.md by sync_baseline.py. Review it: delete what the baseline now covers. -->\n\n"
            tail += proj_text.strip() + "\n"
    return head + tail


def parse_args():
    """Read the command line; stop when --timezone is not a known IANA name.

    Returns:
        The parsed command line (argparse.Namespace).
    """
    ap = argparse.ArgumentParser(description="Sync this project to the archimedes_lever baseline.")
    ap.add_argument("--apply", action="store_true", help="write the files (default: dry run)")
    ap.add_argument("--baseline", default=DEFAULT_BASELINE)
    ap.add_argument("--name")
    ap.add_argument("--repo")
    ap.add_argument("--purpose")
    ap.add_argument("--owner")
    ap.add_argument("--timezone", help="IANA time zone for project log times, for example Europe/Berlin")
    ap.add_argument("--short-name", help="the first part of each session title, for example Anax (default: the project's "
                    "- Short name: line, else the first word of the project name)")
    ap.add_argument("--tier", choices=TIERS, help="kit tier (default: the project's - Tier: line, else full)")
    ap.add_argument("--mode", choices=("vendored", "cached"),
                    help="kit script delivery mode (default: keep existing .check.lock mode)")
    ap.add_argument("--fleet", action="store_true",
                    help="sync every sibling fleet repo listed in kit.config.json that is cloned next to the kit")
    ap.add_argument("--set-tier", choices=TIERS, help="apply the tier to this repo in place")
    ap.add_argument("--lock-here", action="store_true", help="write the kit lock for this repo as it is")
    ap.add_argument("--kit-commit", help="with --lock-here: the kit commit these files came from (default: the branch "
                    "kit-main, else unknown)")
    args = ap.parse_args()
    if not args.baseline and not args.fleet:
        ap.error("no --baseline given and no \"kit_url\" in kit.config.json (scripts/kit_config.py)")
    if args.timezone and not valid_timezone(args.timezone):
        die(f"time zone {args.timezone!r} is not a known IANA name (for example UTC, Europe/Berlin)")
    return args


def new_log(base, root, proj_text, agents_text, owner, tier):
    """The docs/LOG.md text to write: a new log on a starter-to-full upgrade, or the Arcs migration; else None.

    Args:
        base: the baseline folder.
        root: the project folder.
        proj_text: the text of the project's AGENTS.md, or None.
        agents_text: the text of the new AGENTS.md.
        owner: the Administrator word to apply.
        tier: the kit tier to apply.
    Returns:
        The new text of docs/LOG.md, or None when it does not change.
    """
    log = root / "docs/LOG.md"
    result = None
    rules = section(proj_text, RULES_HEADING) if proj_text is not None else ""
    upgrading = tier == "full" and header_tier(proj_text or "") == "starter"
    if upgrading and not log.is_file() and not re.search(r"(?i)project log", rules or "") and log_template(base).exists():
        zone = header_timezone(agents_text) or "UTC"
        stamp = log_stamp(zone)
        text = re.sub(r"(?m)^> Template: first use fills in.*\n", "", log_template(base).read_text(encoding="utf-8"))  # kit-only note, as bootstrap.sh
        name, _, _ = header_values(agents_text)
        for key, val in (("PROJECT_NAME", name or "Project"), ("TIMEZONE", zone),
                         ("DATE", stamp[:10]), ("TIME", stamp[11:])):
            text = text.replace("{{" + key + "}}", val)
        result = apply_owner(text, owner)
    if log.is_file():
        migrated = migrate_arcs(log.read_text(encoding="utf-8"))
        if migrated != log.read_text(encoding="utf-8"):
            result = migrated
    return result


def project_owner(root, args):
    """The Administrator word of this sync: --owner, else the project's "- Owner:" line, else the baseline's word.

    Args:
        root: the project folder.
        args: the parsed command line.
    Returns:
        The Administrator word; the sync stops when it holds a character that the baseline text cannot hold.
    """
    proj_agents = root / "AGENTS.md"
    owner = args.owner or header_owner(proj_agents.read_text(encoding="utf-8") if proj_agents.exists() else "") or BASELINE_OWNER
    if not re.fullmatch(OWNER_RE, owner):
        die(f"owner {owner!r}: use letters, digits, space . _ , ( ) - only")
    return owner


def planned_files(base, root, args):
    """Map each project path to its synced text, and return it with the tier.

    Args:
        base: the baseline folder.
        root: the project folder.
        args: the parsed command line.
    Returns:
        (new, tier): a dict of project path to the synced text, and the tier.
    """
    proj_agents = root / "AGENTS.md"
    proj_text = proj_agents.read_text(encoding="utf-8") if proj_agents.exists() else None
    owner = project_owner(root, args)
    tier = args.tier or header_tier(proj_text or "")
    copy_files, copy_if_missing = tier_files(tier, root)
    try:
        prev_lock = check_lock.load(root) or {}
    except ValueError:
        prev_lock = {}
    if prev_lock.get("skills_mode") == "plugin":
        copy_files = [f for f in copy_files if not plugin_skill(f)]
    eff_mode = None if args.mode == "vendored" else (args.mode or prev_lock.get("mode"))
    cached_mode = eff_mode == "cached"
    tracked_scripts = set()
    if cached_mode:
        tracked_scripts = set(git("ls-files", "-z", "--", "scripts/", cwd=root).split("\0"))
        tracked_scripts.update({"scripts/kit", "scripts/check.sh", "scripts/git-hooks/pre-push",
                           "scripts/checkin_clones.sh", "scripts/session_checkin.sh"})  # the SessionStart hook calls them before any kit install
    new = {}
    new["AGENTS.md"] = build_agents((base / "AGENTS.md").read_text(encoding="utf-8"), proj_text, args, owner, tier, is_dod=is_dod_repo(root))
    claude = root / "CLAUDE.md"
    old_claude = claude.read_text(encoding="utf-8") if claude.exists() else ""
    if not any(ln.strip() == "@AGENTS.md" for ln in old_claude.splitlines()):
        new["CLAUDE.md"] = "@AGENTS.md\n" + ("\n" + old_claude if old_claude.strip() else "")
    for rel in copy_files:
        if cached_mode and rel.startswith("scripts/") and rel not in tracked_scripts:
            continue
        if (base / rel).exists():
            text = (base / rel).read_text(encoding="utf-8")
            new[rel] = text if rel in NO_OWNER_RENAME else apply_owner(text, owner)
    dod, dod_notes = dod_files(base, root, DOD_FILES)
    new.update(dod)
    tuned, notes = plan_if_missing(base, root, copy_if_missing, owner, args.baseline)
    new.update(tuned)
    COPY_NOTES[:] = notes + dod_notes
    decisions = root / "docs/DECISIONS.md"
    if "scripts/log_check.py" in copy_files and decisions.is_file():
        marked = decisions_marker(decisions.read_text(encoding="utf-8"))
        if marked != decisions.read_text(encoding="utf-8"):
            new["docs/DECISIONS.md"] = marked
    if (base / ".claude/settings.json").exists():
        new[".claude/settings.json"] = merge_settings(base / ".claude/settings.json", root / ".claude/settings.json")
    if (base / ".gitignore").exists():
        new[".gitignore"] = merge_lines(base / ".gitignore", root / ".gitignore")
    log_text = new_log(base, root, proj_text, new["AGENTS.md"], owner, tier)
    if log_text is not None:
        new["docs/LOG.md"] = log_text
    if (base / "LICENSE").exists():
        new["docs/archimedes_lever-LICENSE.txt"] = (base / "LICENSE").read_text(encoding="utf-8")
    return new, tier


def run_fleet(kit_root, args):
    """Run sync_baseline.py across every sibling fleet repo listed in kit.config.json.

    Args:
        kit_root: path to the local kit repository.
        args: parsed CLI arguments (--apply and --mode are forwarded).
    Returns:
        Exit code 0 if all present repos succeeded, 1 if any failed.
    """
    sources = kit_config.value("token_log_sources") or []
    if not sources:
        die("fleet sync: kit.config.json lists no token_log_sources")
    parent = kit_root.parent
    failed = []
    for url in sources:
        name = url.rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
        repo = parent / name
        if repo.resolve() == kit_root.resolve():
            continue  # the kit repo is the baseline, not a target
        if not (repo / ".git").exists():
            print(f"SKIP  {name}: not cloned at {repo}")
            continue
        cmd = [sys.executable, str(kit_root / "scripts/sync_baseline.py"), "--baseline", str(kit_root)]
        if args.mode:
            cmd += ["--mode", args.mode]
        if args.apply:
            cmd.append("--apply")
        print(f"=== {name} ===")
        res = subprocess.run(cmd, cwd=repo, check=False)
        if res.returncode != 0:
            failed.append(name)
    if failed:
        die(f"fleet sync failed for: {', '.join(failed)}")


def main():
    """Sync the project: show the diff (dry run) or write it (--apply); or apply --set-tier, --lock-here, or --fleet."""
    args = parse_args()
    try:
        root = Path(git("rev-parse", "--show-toplevel"))
    except subprocess.CalledProcessError:
        die("run this inside the project git repo")
    if args.fleet:
        run_fleet(root, args)
        return
    if args.set_tier:
        set_tier(root, args.set_tier)
        return
    if args.lock_here:  # bootstrap: this clone of the kit becomes a project; lock its kit files as they are now
        write_lock(root, root, COPY_FILES, COPY_FILES, kit_commit_here(root, args.kit_commit), mode=args.mode)
        return

    with tempfile.TemporaryDirectory() as tmp:
        base = get_baseline(args.baseline, tmp)
        if base.resolve() == root.resolve():
            die("this is the baseline repo itself; run the script in a project repo")
        print(f"Kit baseline: {baseline_sha(base)}. A sync writes the kit lock {check_lock.LOCK} (the kit version and a "
              "hash of each kit file); the project does not keep the sync tools.")
        check_placeholders(root)
        new, tier = planned_files(base, root, args)
        kept = kept_overrides(root)
        for rel in kept:
            new.pop(rel, None)
        if kept:
            print(f"Kept {len(kept)} project override(s) unchanged since their relock: {', '.join(sorted(kept))}.")
        stop_on_changed_kit_files(base, root, new, project_owner(root, args), COPY_FILES, copy_state)
        changed = show_diff(root, new)
        agents = root / "AGENTS.md"
        repo = args.repo or (header_values(agents.read_text(encoding="utf-8"))[1] if agents.is_file() else None)
        report_leftovers(root, tier, ADVANCED_FILES, MOVED_FILES, KIT_ONLY_FILES, repo)
        for note in COPY_NOTES:
            print(note)
        for matcher in changed_matchers(REPLACED_HOOKS, base / ".claude/settings.json"):
            print("An older kit hook entry is replaced by the kit's. If you had added tool names to its matcher, add a "
                  f"hook entry of your own for them. The old matcher: {matcher}")
        if not changed:
            print("No changes: the project already matches the baseline.")
            if args.apply:
                write_lock(base, root, new, tier_files(tier, root)[0], mode=args.mode)
            return
        print(f"\n{len(changed)} file(s) to change: {', '.join(changed)}")
        if not args.apply:
            print("Dry run: nothing written. Run again with --apply to write.")
            return
        write_files(base, root, new, changed, tier_files(tier, root)[0], mode=args.mode)


if __name__ == "__main__":
    main()
