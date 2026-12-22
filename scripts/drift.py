#!/usr/bin/env python3
"""Report how a project repo differs from the archimedes_lever baseline. Report only: it never writes project files.

Usage:
    python3 scripts/drift.py [--project DIR] [--baseline PATH_OR_URL] [--owner NAME] [--strict]
    python3 scripts/drift.py --test        # self-test (cases: scripts/drift_test.py); prints DRIFT TEST PASS

For each "## " section of the baseline AGENTS.md above "## Project rules" (owner name and header placeholders
applied as sync_baseline.py would; --owner NAME for a repo with no "- Owner:" line, as for sync), it prints one of:
    same       the project has the section with the same text (whitespace ignored)
    changed    the project has a section with that heading but other text; NN% = text similarity,
               "missing lines" = baseline lines not found anywhere in the project AGENTS.md
    missing    no section with that heading
"## Commands" is project-owned and only checked for presence.
The project's "- Tier:" line (sync_baseline.header_tier) picks the baseline text and files: a starter project is not
compared with the advanced parts. For each file sync_baseline.py copies: same, differs or missing. For a file a
project may tune (sync_baseline.COPY_IF_MISSING): same, older (an earlier kit version that the project never changed:
a sync replaces it), tuned (the project changed it: a sync keeps it) or differs (the baseline has no git history to
tell which). It also checks the .claude/settings.json deny rules and hook events, the kit lock (.check.lock), and
docs/LOG.md (present, and "LOG CHECK PASS" from scripts/log_check.py).

The numbers say where a repo has drifted, not which side is right: a project may keep its own wording on purpose
(for example a repo whose rules predate the baseline). Use the report to choose hand edits or a sync.
Exit 0 always, unless --strict and something is not "same" (exit 1).
Standard library only; it imports sync_baseline.py from this folder for the shared parsing.
Prevents: a project's AGENTS.md sections drift from the kit baseline without anyone seeing it
Network: the baseline repo, only when --baseline is a URL (one git clone); none for a local folder and in the self-test.
    The fleet matrix runs each app's own scripts/anax_stub.py html --check, which fetches the locked Anax files from GitHub
    once per lock (each app's .anax-cache keeps them).
Writes: none (the self-test: temporary folders); the fleet matrix: each app's .anax-cache (git-ignored).
Credentials: none itself; a clone uses the credentials git already has.
"""
import argparse
import difflib
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sync_baseline as sb  # noqa: E402

PROJECT_OWNED = {sb.COMMANDS_HEADING}


def norm(text):
    """text with each run of whitespace made one space, trimmed (so layout changes compare the same)."""
    return re.sub(r"\s+", " ", text).strip()


def sections(text, stop=None):
    """Return {heading_line: section_text} for '## ' headings outside code fences, up to `stop` if given."""
    marks = list(sb.headings(text))
    out = {}
    for i, (pos, line) in enumerate(marks):
        if stop and line == stop:
            break
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        out.setdefault(line, text[pos:end])
    return out


def baseline_head(base_text, proj_text, owner, is_dod=True):
    """The baseline AGENTS.md above "## Project rules", with the project's header values, tier and owner applied.

    Args:
        base_text: the text of the baseline AGENTS.md.
        proj_text: the text of the project's AGENTS.md (may be empty).
        owner: the Administrator word to put in place of the baseline's.
        is_dod: True when the project enables dod-security or nipr-safe (default True).
    Returns:
        The baseline text above "## Project rules" as a string.
    """
    cut = sb.find_heading(base_text, sb.RULES_HEADING)
    head = base_text[:cut] if cut >= 0 else base_text
    name, repo, purpose = sb.header_values(proj_text or "")
    tier = sb.header_tier(proj_text or "")
    for key, val in (("PROJECT_NAME", name), ("REPO", repo), ("PURPOSE", purpose), ("OWNER", sb.BASELINE_OWNER),
                     ("TIMEZONE", sb.header_timezone(proj_text or "")), ("TIER", tier),
                     ("SHORT_NAME", sb.header_short_name(proj_text, name))):
        if val:
            head = head.replace("{{" + key + "}}", val)
    return sb.apply_owner(sb.apply_dod(sb.apply_tier(head, tier), is_dod), owner)


def agents_rows(proj_text, head):
    """Rows for each baseline AGENTS.md section: same, changed (with similarity) or missing.

    Args:
        proj_text: the text of the project's AGENTS.md (may be empty).
        head: the baseline text from baseline_head().
    Returns:
        A list of ("AGENTS.md", section, status, detail) rows.
    """
    rows = []
    proj_secs = sections(proj_text)
    proj_lines = {norm(line) for line in proj_text.splitlines() if norm(line)}
    if not proj_text:
        rows.append(("AGENTS.md", "file", "missing", ""))
    for heading, body in sections(head).items():
        name = heading[3:]
        if heading not in proj_secs:
            rows.append(("AGENTS.md", name, "missing", ""))
            continue
        if heading in PROJECT_OWNED:
            rows.append(("AGENTS.md", name, "same", "project-owned; presence only"))
            continue
        a, b = norm(body), norm(proj_secs[heading])
        if a == b:
            rows.append(("AGENTS.md", name, "same", ""))
            continue
        ratio = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
        lines = [norm(line) for line in body.splitlines()[1:] if norm(line)]
        gone = sum(1 for line in lines if line not in proj_lines)
        rows.append(("AGENTS.md", name, "changed", f"{ratio:.0%} similar; {gone}/{len(lines)} baseline lines missing"))
    if sb.find_heading(proj_text, sb.RULES_HEADING) < 0 and proj_text:
        rows.append(("AGENTS.md", "Project rules", "missing", "no baseline layout; sync would migrate the whole file"))
    return rows


TUNABLE = {"same": ("same", ""), "missing": ("missing", ""),
           "older": ("older", "an earlier kit version, never changed here: a sync replaces it"),
           "tuned": ("tuned", "changed by this project: a sync keeps it"),
           "unknown": ("differs", "may be tuned per project (the baseline has no git history to tell)")}


def file_rows(project, base, tier, owner):
    """Rows for each file sync_baseline.py copies in this tier.

    Args:
        project: the project folder.
        base: the baseline folder.
        tier: the project's tier.
        owner: the project's owner word.

    Returns:
        A list of ("file", path, status, detail): same, differs or missing; for a file a project may tune: same,
        older, tuned, differs or missing (sync_baseline.copy_state).
    """
    rows = []
    copy_files, copy_if_missing = sb.tier_files(tier, project)
    for rel in copy_files:
        src, dst = base / rel, project / rel
        if not src.exists():
            continue
        if not dst.exists():
            rows.append(("file", rel, "missing", ""))
            continue
        want = src.read_text()
        if rel not in sb.NO_OWNER_RENAME:
            want = sb.apply_owner(want, owner)
        rows.append(("file", rel, "same" if want == dst.read_text() else "differs", ""))
    for rel in copy_if_missing:
        if (base / rel).exists():
            rows.append(("file", rel, *TUNABLE[sb.copy_state(base, project, rel, owner)[0]]))
    return rows


def settings_rows(project, base):
    """Rows for the .claude/settings.json deny rules and hook events of the baseline.

    Args:
        project: the project folder.
        base: the baseline folder.
    Returns:
        A list of ("settings", item, status, detail) rows (empty when the baseline has no settings file).
    """
    rows = []
    bset, pset = base / ".claude/settings.json", project / ".claude/settings.json"
    if bset.exists():
        try:
            b = json.loads(bset.read_text())
            p = json.loads(pset.read_text()) if pset.exists() else {}
            deny_missing = [r for r in b.get("permissions", {}).get("deny", [])
                            if r not in (p.get("permissions") or {}).get("deny", [])]
            rows.append(("settings", "deny rules", "same" if not deny_missing else "differs",
                         f"{len(deny_missing)} missing: {', '.join(deny_missing)}" if deny_missing else ""))
            for event in (b.get("hooks") or {}):
                mine = (p.get("hooks") or {}).get(event) or []
                gone = [e for e in b["hooks"][event] if e not in mine]
                rows.append(("settings", f"hook {event}", "missing" if not mine else "differs" if gone else "same",
                             "the project's entries differ from the kit's hook" if mine and gone else ""))
        except (ValueError, AttributeError) as e:
            rows.append(("settings", ".claude/settings.json", "differs", f"not valid JSON ({e})"))
    return rows


def pin_row(project, base):
    """The row for the kit lock (.check.lock): missing, or same/differs against the baseline's HEAD.

    Args:
        project: the project folder.
        base: the baseline folder.
    Returns:
        One ("pin", ".check.lock", status, detail) row.
    """
    try:
        base_sha = sb.git("rev-parse", "HEAD", cwd=base)
    except subprocess.CalledProcessError:
        base_sha = None
    try:
        lock = sb.check_lock.load(project)
    except ValueError:
        lock = None
    if lock is None:
        return ("pin", ".check.lock", "missing", "never synced with the kit lock")
    sha = str(lock.get("commit", ""))
    same = bool(base_sha) and base_sha.startswith(sha[:7]) and sha[:7] != ""
    return ("pin", ".check.lock", "same" if same else "differs",
            f"pinned {sha[:7] or '?'}, baseline {base_sha[:7] if base_sha else '?'}")


LOG_ELSEWHERE_RE = re.compile(r"(?im)^\s*-\s*(?:\*\*)?(?:project|central)\s+log\b[^\n]*?(https?://\S+|(?<![\w/])[\w.~-]*/[\w./~-]+)")


def log_kept_elsewhere(rules):
    """True when the Project rules name another place for the log: a line "- Project log ..." or "- Central log ..."
    with a URL or a path (or, as before 2026-11-18, the words "project log location")."""
    return bool(LOG_ELSEWHERE_RE.search(rules) or re.search(r"(?i)project log location", rules))


def log_rows(project, base, proj_text, tier):
    """The row for docs/LOG.md (none in the starter tier): kept elsewhere, missing, or the log check's verdict.

    Args:
        project: the project folder.
        base: the baseline folder.
        proj_text: the text of the project's AGENTS.md.
        tier: the project's tier.
    Returns:
        A list with one ("log", "docs/LOG.md", status, detail) row, or an empty list.
    """
    log = project / "docs/LOG.md"
    checker = base / "scripts/log_check.py"
    rules = sb.section(proj_text, sb.RULES_HEADING) or ""
    if tier == "starter":
        return []  # no project log in the starter tier
    if not log.exists() and log_kept_elsewhere(rules):
        return [("log", "docs/LOG.md", "same", "kept elsewhere, named in Project rules")]
    if not log.exists():
        return [("log", "docs/LOG.md", "missing", "Project rules name no other place")]
    if checker.exists():
        r = subprocess.run([sys.executable, str(checker), str(log)], capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or ["?"])[-1]
        return [("log", "docs/LOG.md", "same" if r.returncode == 0 else "differs", last)]
    return []


def report(project, base, owner=None):
    """Return (rows, not_same_count). rows = list of (area, item, status, detail).

    Args:
        project: the project folder.
        base: the baseline folder.
        owner: the Administrator word, or None to read it from the project.
    Returns:
        (rows, not_same): the rows and the count of rows whose status is not "same".
    """
    proj_agents = project / "AGENTS.md"
    proj_text = proj_agents.read_text() if proj_agents.exists() else ""
    owner = owner or sb.header_owner(proj_text) or sb.BASELINE_OWNER
    base_text = (base / "AGENTS.md").read_text()
    rows = agents_rows(proj_text, baseline_head(base_text, proj_text, owner, is_dod=sb.is_dod_repo(project)))
    tier = sb.header_tier(proj_text)
    rows += file_rows(project, base, tier, owner)
    rows += settings_rows(project, base)
    rows.append(pin_row(project, base))
    rows += log_rows(project, base, proj_text, tier)
    not_same = sum(1 for r in rows if r[2] != "same")
    return rows, not_same


def print_report(project, rows, not_same):
    """Print one line per row and the DRIFT summary line."""
    print(f"Drift report: {project}")
    width = max(len(f"{a}: {i}") for a, i, _, _ in rows) if rows else 10
    for area, item, status, detail in rows:
        print(f"  {status:8} {(area + ': ' + item):<{width}}  {detail}".rstrip())
    print(f"DRIFT: {not_same} of {len(rows)} item(s) not the same as the baseline")


RE_WF_USES = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")
# A kit reusable workflow may also pin the kit minor tag vX.Y, which release.yml moves to each tested patch (2026-12-10).
RE_VALID_PIN = re.compile(r"^(?:\./.*|.+@(?:[0-9a-f]{40}|(?:(?:kit|engine|schima)-)?v\d+\.\d+\.\d+)|"
                          r"rhope-ops/archimedes_lever/\.github/workflows/[\w.-]+@v\d+\.\d+)$")
LOCK_COLS = ("repo", ".check.lock", "anax.lock", "schima.lock", "workflows", "app-html", "teams-card", "clean")


def _discover_fleet_repos(fleet_root, base_name):
    """Return sorted sibling DoD365 repository directories under fleet_root excluding kit and logs.

    Args:
        fleet_root: directory containing sibling rhope-ops checkouts.
        base_name: directory name of the baseline kit repo to exclude.

    Returns:
        List of Path objects representing synced or DoD365 sibling repositories.
    """
    if not fleet_root.is_dir():
        return []
    repos = []
    markers = (".check.lock", "scripts/anax.lock.json", "engine/anax_build.py", "schima/packager.py")
    for child in sorted(fleet_root.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name in (base_name, "archimedes_lever", "logs") or child.name.startswith("."):
            continue
        if any((child / m).exists() for m in markers):
            repos.append(child)
    return repos


def _lock_status(lock_path, required_tool=None):
    """Inspect a JSON lock file (anax.lock.json or schima.lock.json) and summarize status.

    Args:
        lock_path: Path to the lock JSON file.
        required_tool: optional relative file path expected in files list (when checked).

    Returns:
        Short status string: 'missing', 'bad', or 'ok (<short7>)'.
    """
    if not lock_path.is_file():
        return "missing"
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8"))
        repo = str(data.get("repo", ""))
        commit = str(data.get("commit", ""))
        files = data.get("files") or []
    except (OSError, ValueError):
        return "bad"
    ok = bool(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) and re.fullmatch(r"[0-9a-f]{40}", commit) and files)
    if ok and required_tool and not any(isinstance(f, dict) and f.get("path") == required_tool for f in files):
        ok = False
    return f"ok ({commit[:7]})" if ok else "bad"


def _workflow_pin_status(repo_dir):
    """Check that every `uses:` entry under .github/workflows/*.yml uses a SHA, release tag, or local path.

    Args:
        repo_dir: repository root Path.

    Returns:
        Status string: 'missing', 'pinned', or 'unpinned(<n>)'.
    """
    wf_dir = repo_dir / ".github/workflows"
    if not wf_dir.is_dir():
        return "missing"
    ymls = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")))
    if not ymls:
        return "missing"
    unpinned = 0
    for yml in ymls:
        for line in yml.read_text(encoding="utf-8", errors="replace").splitlines():
            m = RE_WF_USES.match(line)
            if m and not RE_VALID_PIN.fullmatch(m.group(1)):
                unpinned += 1
    return "pinned" if unpinned == 0 else f"unpinned({unpinned})"


def _subcheck_ok(cmd):
    """Run a quiet subprocess verifier and return True when exit code is zero.

    Args:
        cmd: command list to execute.

    Returns:
        Boolean indicating zero exit code.
    """
    return subprocess.run(cmd, capture_output=True, text=True).returncode == 0


def _schima_lock_status(repo_dir, is_packager):
    """Return Schima lock cell status for a sibling repo."""
    if is_packager:
        return "n/a"
    lock = repo_dir / "scripts/schima.lock.json"
    if lock.is_file():
        return _lock_status(lock)
    need = (repo_dir / "scripts/schima_stub.py").is_file() or (repo_dir / "schemas/flows").is_dir()
    return "missing" if need else "none"


def _app_html_status(repo_dir):
    """Return the app-html cell: the page check of the Anax lock (anax_stub.py html --check) or of the engine repo.

    Args:
        repo_dir: sibling repository Path that has app sources (app/src or engine/admin/src manifests).

    Returns:
        "ok", "stale" (the assembler names a page that differs from its sources), "error" (the check did not get to the
        pages: a fetch error, a lock without the assembler, a stub failure) or "no-stub" (no way to run the check).
    """
    if (repo_dir / "engine/app_html.py").is_file():  # the engine repo (Anax): its own assembler, no lock
        cmd = [sys.executable, str(repo_dir / "engine/app_html.py"), "--check"]
    elif (repo_dir / "scripts/anax_stub.py").is_file():
        cmd = [sys.executable, str(repo_dir / "scripts/anax_stub.py"), "html", "--check", "--app-root", str(repo_dir)]
    else:
        return "no-stub"
    done = subprocess.run(cmd, capture_output=True, text=True, cwd=repo_dir)
    if done.returncode == 0:
        return "ok"
    return "stale" if "APP BUILD FAIL" in done.stdout + done.stderr else "error"


CARD_FILES = ("scripts/build_teams_card.py", "scripts/build_teams_card_test.py", "docs/templates/TEAMS_CARD.md")


def _card_status(repo_dir, base):
    """Return the teams-card cell: is the card what its own builder writes, and has the engine repo the kit's builder?

    The kit and Anax each hold the card builder, its test and its template. This is the one place that sees both.
    An app's card comes from the Anax copy that its lock pins (check.sh "teams card"), so that copy checks it.

    Args:
        repo_dir: sibling repository Path.
        base: kit repository Path containing build_teams_card.py.

    Returns:
        "missing" (no card), "differs" (the kit and the engine repo have other CARD_FILES), "not cached" (the locked builder
        is not in .anax-cache, or is not the file of the lock: run scripts/check.sh in that repo), "ok" or "stale".
    """
    card_path = repo_dir / "docs/TEAMS_CARD.md"
    if not card_path.is_file():
        return "missing"
    builder, lock_path = base / CARD_FILES[0], repo_dir / "scripts/anax.lock.json"
    if (repo_dir / "engine/anax_build.py").is_file():
        if any(not (repo_dir / rel).is_file() or (repo_dir / rel).read_text(encoding="utf-8") != (base / rel).read_text(encoding="utf-8")
               for rel in CARD_FILES):
            return "differs"
    elif lock_path.is_file():
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        pins = {f["path"]: f["sha256"] for f in lock.get("files", []) if isinstance(f, dict) and f.get("path") in CARD_FILES}
        cache = repo_dir / ".anax-cache" / str(lock.get("commit", ""))
        for rel in (CARD_FILES[0], CARD_FILES[2]):
            path = cache / rel
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != pins.get(rel):
                return "not cached"
        builder = cache / CARD_FILES[0]
    return "ok" if _subcheck_ok([sys.executable, str(builder), "--repo-root", str(repo_dir), "--output", str(card_path), "--check"]) else "stale"


def _app_and_card_status(repo_dir, base):
    """Return (app_html_status, teams_card_status) tuple for a sibling repository.

    Args:
        repo_dir: sibling repository Path.
        base: kit repository Path containing build_teams_card.py.

    Returns:
        Two-string tuple (app_val, card_val).
    """
    has_app_src = any((repo_dir / g).parent.is_dir() and list(repo_dir.glob(g))
                      for g in ("app/src/*.manifest.json", "engine/admin/src/*.manifest.json"))
    has_raw_html = bool(list((repo_dir / "app").glob("*.html"))) if (repo_dir / "app").is_dir() else False
    if has_app_src:
        app_val = _app_html_status(repo_dir)
    else:
        app_val = "unbuilt" if has_raw_html else "none"
    return app_val, _card_status(repo_dir, base)


def _repo_lock_row(repo_dir, base, base_head):
    """Evaluate lock, workflow, app-html, and Teams card status for one sibling repository.

    Args:
        repo_dir: target sibling repository Path.
        base: kit baseline repository Path holding build_teams_card.py.
        base_head: 40-char git HEAD SHA of the baseline kit (or empty string).

    Returns:
        Dictionary keyed by LOCK_COLS column names.
    """
    is_engine = (repo_dir / "engine/anax_build.py").is_file()
    kit_stat = pin_row(repo_dir, base)
    c_val = "same" if kit_stat[2] == "same" else kit_stat[2]
    anax_val = "n/a" if is_engine else _lock_status(repo_dir / "scripts/anax.lock.json")
    schima_val = _schima_lock_status(repo_dir, (repo_dir / "schima/packager.py").is_file())
    wf_val = _workflow_pin_status(repo_dir)
    app_val, card_val = _app_and_card_status(repo_dir, base)
    clean = (
        c_val == "same"
        and (anax_val == "n/a" or anax_val.startswith("ok"))
        and (schima_val in ("n/a", "none") or schima_val.startswith("ok"))
        and wf_val == "pinned"
        and app_val in ("ok", "none")
        and card_val == "ok"
    )
    _ = base_head
    return {
        "repo": repo_dir.name, ".check.lock": c_val, "anax.lock": anax_val,
        "schima.lock": schima_val, "workflows": wf_val, "app-html": app_val,
        "teams-card": card_val, "clean": "yes" if clean else "no",
    }


def fleet_lock_matrix(fleet_root, base):
    """Build cross-repo lock, workflow pin, app-html build, and Teams card freshness matrix.

    Args:
        fleet_root: parent workspace folder holding sibling repositories.
        base: kit baseline repository Path.

    Returns:
        Tuple (rows, clean_count) where rows is a list of LOCK_COLS dicts.
    """
    try:
        head_sha = sb.git("rev-parse", "HEAD", cwd=base)
    except subprocess.CalledProcessError:
        head_sha = ""
    rows = [_repo_lock_row(r, base, head_sha) for r in _discover_fleet_repos(fleet_root, base.name)]
    clean_count = sum(1 for row in rows if row["clean"] == "yes")
    return rows, clean_count


def print_lock_matrix(fleet_root, rows, clean_count):
    """Print aligned cross-repo fleet lock audit matrix and summary footer.

    Args:
        fleet_root: parent workspace Path shown in header.
        rows: list of row dictionaries from fleet_lock_matrix().
        clean_count: number of clean rows.

    Returns:
        None.
    """
    print(f"Fleet lock matrix: {fleet_root}")
    widths = {col: max([len(col)] + [len(row[col]) for row in rows]) for col in LOCK_COLS}
    header = "  ".join(col.ljust(widths[col]) for col in LOCK_COLS)
    print(f"  {header}")
    print(f"  {'  '.join('-' * widths[col] for col in LOCK_COLS)}")
    for row in rows:
        print("  " + "  ".join(row[col].ljust(widths[col]) for col in LOCK_COLS))
    print(f"FLEET LOCKS: {clean_count}/{len(rows)} clean")


def self_test():
    """Compare sample projects with this baseline repo (the cases: scripts/drift_test.py); prints one line per
    case and DRIFT TEST PASS or FAIL.

    Returns:
        0 when every case passes or the test is skipped, else 1.
    """
    import drift_test  # scripts/drift_test.py: kept apart (docs/code-standard.md C4)
    return drift_test.run()


def main():
    """Parse CLI options; run self-test, cross-repo lock matrix, or single-repo drift report.

    Returns:
        The exit code: 0, or 1 when --strict is set and anything differs or is uncleaned.
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--project", default=".", help="project repo folder (default: current folder)")
    ap.add_argument("--baseline", default=sb.DEFAULT_BASELINE, help="baseline folder or git URL")
    ap.add_argument("--owner", help="owner name for a project AGENTS.md without a \"- Owner:\" line")
    ap.add_argument("--locks", action="store_true", help="audit cross-repo locks, workflow pins, app builds, and cards")
    ap.add_argument("--fleet-root", help="parent workspace folder containing sibling repos for --locks")
    ap.add_argument("--strict", action="store_true", help="exit 1 when anything is not the same")
    ap.add_argument("--test", action="store_true", help="run the self-test")
    a = ap.parse_args()
    if a.test:
        return self_test()
    if not a.baseline:
        ap.error("no --baseline given and no \"kit_url\" in kit.config.json (scripts/kit_config.py)")
    project = pathlib.Path(a.project).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        base = sb.get_baseline(a.baseline, tmp)
        if a.locks:
            root = pathlib.Path(a.fleet_root).resolve() if a.fleet_root else project.parent
            rows, clean = fleet_lock_matrix(root, base)
            print_lock_matrix(root, rows, clean)
            return 1 if a.strict and clean < len(rows) else 0
        rows, not_same = report(project, base, a.owner)
        print_report(project, rows, not_same)
    return 1 if a.strict and not_same else 0


if __name__ == "__main__":
    sys.exit(main())
