#!/usr/bin/env python3
"""Measure the layout of every app screen in headless Chromium and fail on the layout rules.

Usage:
    python3 scripts/check_app_layout.py [ROOT]                  # every app page that the build manifests name
    python3 scripts/check_app_layout.py --file PATH.html        # one page
    python3 scripts/check_app_layout.py --out DIR [ROOT]        # write DIR/<slug>/layout-snapshot.json
    python3 scripts/check_app_layout.py --allow-missing [ROOT]  # a SKIP line (exit 0) when Playwright or Chromium is missing
    (without --allow-missing, a missing browser prints APP LAYOUT SKIP and exits 2: nothing was measured, so no PASS)
    python3 scripts/check_app_layout.py --test                  # self-test; prints APP LAYOUT TEST PASS

Inputs: app/src/*.manifest.json and engine/admin/src/*.manifest.json (their "output" page), else app/*.html and
engine/admin/*.html; scripts/check_app_layout_probe.js measures each screen in the page.
Each page opens with "?sample=full" (the standalone sample data hook, where the app has one) at 1440x900 and 720x900,
in light, dark and forced colors (High Contrast). The tutorial is marked done and every open dialog is hidden; each
rail view and Settings is measured in turn.
Fails on (docs/standards/app-layout-rules.md): horizontal overflow over 0 px; controls in one row of .field-row,
.toolbar or .row-actions with unequal height or top edge (over 1 px); row buttons of unequal width in one column; table
text off the centre line of the row buttons (over 2 px); visible inputs without a visible label; more than one visible
primary button; in forced colors, a selected row without an outline or border and a switch or progress bar without a
border.
Opt-in: findings FAIL only where .check has `ui-system: 2` (scripts/build_app_html.py ui_system_level); elsewhere
they print as WARN lines and the check passes, so a kit sync never turns an app that is not reworked yet red.
Outputs: one FAIL (or WARN) line per finding and APP LAYOUT PASS/FAIL; a JSON measurement snapshot per app for review diffs
(sorted keys, whole pixels, no time stamps): DIR/<slug>/layout-snapshot.json, by default under the git folder
(.git/app-layout/), so a run changes no tracked file.
Standard library + Playwright Python with Chromium (the checks in CI and browser verification; --test runs its
browser part only when Chromium starts).
Prevents: cramped, misaligned and uneven screens coming back after the fleet layout rework (2026-12-09).
Network: none (every request that is not local is aborted, as in scripts/check_app_playwright.py).
Writes: the snapshot files named above (self-test: temporary folders only).
Credentials: none.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
PROBE_JS_PATH = SCRIPT_DIR / "check_app_layout_probe.js"
sys.path.insert(0, str(SCRIPT_DIR))

import build_app_html  # noqa: E402 - the one manifest discovery
from check_app_playwright import is_allowed_request_url  # noqa: E402 - the one air-gap rule for app pages
from build_app_html import UI_SYSTEM_ENFORCED, ui_system_level  # noqa: E402 - the one opt-in switch for the layout rules

HTML_GLOBS = ("app/*.html", "engine/admin/*.html")
WIDTHS = (1440, 720)
HEIGHT = 900
MODES = ("light", "dark", "forced")
SNAPSHOT_NAME = "layout-snapshot.json"
SETTLE_MS = 250
MISSING_HINT = "Playwright or Chromium is missing: pip install playwright, then python3 -m playwright install chromium"

# Runs before the page scripts: the tutorial counts as done (key rhope_tut_done_<slug>_v1) and folded sections open.
INIT_JS = """(() => { try {
  localStorage.setItem('rhope_tut_done_' + %s + '_v1', '1');
  Object.keys(localStorage).filter((k) => k.indexOf('shell.collapse.') === 0).forEach((k) => localStorage.removeItem(k));
} catch (e) { /* storage blocked: the dialogs are hidden after load */ } })();"""
HIDE_DIALOGS_JS = """() => { document.querySelectorAll('.modal-backdrop').forEach((n) => { n.hidden = true; }); }"""
LIST_VIEWS_JS = """() => {
  const v = Array.from(document.querySelectorAll('.rail-nav-btn[data-view]')).map((b) => b.getAttribute('data-view'));
  if (document.getElementById('viewSettings')) v.push('settings');
  return v.filter((x, i) => x && v.indexOf(x) === i);
}"""
SWITCH_JS = """(v) => { if (window.RhopeShell && window.RhopeShell.switchView) { window.RhopeShell.switchView(v); return true; }
  const b = document.querySelector('.rail-nav-btn[data-view="' + v + '"]'); if (b) { b.click(); return true; } return false; }"""


def discover_targets(root: pathlib.Path, explicit: pathlib.Path | None = None) -> list[tuple[str, pathlib.Path]]:
    """Return (slug, page) pairs: each build manifest's output page, else the app HTML files.

    Args:
        root: repository root Path.
        explicit: one HTML file given with --file, or None.

    Returns:
        Sorted list of (slug, existing HTML Path) pairs.
    """
    if explicit is not None:
        return [(explicit.stem, explicit.resolve())] if explicit.is_file() else []
    out: dict[pathlib.Path, str] = {}
    for mpath in build_app_html.discover_manifests(root):
        try:
            data = json.loads(mpath.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        slug = str(data.get("slug") or mpath.name.replace(".manifest.json", "")).strip()
        page = (root / str(data.get("output") or f"app/{slug}.html").strip()).resolve()
        if page.is_file():
            out.setdefault(page, slug)
    if not out:
        for pat in HTML_GLOBS:
            for page in sorted(root.glob(pat)):
                if page.is_file():
                    out.setdefault(page.resolve(), page.stem)
    return sorted(((slug, page) for page, slug in out.items()), key=lambda p: str(p[1]))


def default_out_dir(root: pathlib.Path) -> pathlib.Path:
    """Return the snapshot folder: <git folder>/app-layout, or a temporary folder outside a git checkout.

    Args:
        root: repository root Path.

    Returns:
        Path of the folder that holds <slug>/layout-snapshot.json.
    """
    proc = subprocess.run(["git", "-C", str(root), "rev-parse", "--absolute-git-dir"], capture_output=True, text=True, check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        return pathlib.Path(proc.stdout.strip()) / "app-layout"
    return pathlib.Path(tempfile.gettempdir()) / "app-layout"


def _combo_key(width: int, mode: str) -> str:
    """Return the snapshot key of one width and colour mode, for example "1440-dark"."""
    return f"{width}-{mode}"


def _measure_combo(browser, slug: str, page_path: pathlib.Path, width: int, mode: str) -> dict:
    """Open one page at one width and colour mode and measure every view.

    Args:
        browser: a launched Playwright Chromium browser.
        slug: the app slug (names the tutorial key).
        page_path: the HTML page to open.
        width: viewport width in CSS px.
        mode: "light", "dark" or "forced".

    Returns:
        {"errors": [page errors], "views": {view: measurement dict}}.
    """
    ctx = browser.new_context(viewport={"width": width, "height": HEIGHT}, device_scale_factor=1,
                              color_scheme="dark" if mode == "dark" else "light",
                              forced_colors="active" if mode == "forced" else "none")
    try:
        ctx.route("**/*", lambda route: route.continue_() if is_allowed_request_url(route.request.url) else route.abort())
        ctx.add_init_script(INIT_JS % json.dumps(slug))
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(page_path.as_uri() + "?sample=full", wait_until="load")
        page.wait_for_timeout(SETTLE_MS)
        page.evaluate("(t) => document.documentElement.setAttribute('data-theme', t)", "dark" if mode == "dark" else "light")
        page.evaluate(PROBE_JS_PATH.read_text(encoding="utf-8"))
        views: dict[str, dict] = {}
        for view in page.evaluate(LIST_VIEWS_JS) or ["main"]:
            page.evaluate(SWITCH_JS, view)
            page.evaluate(HIDE_DIALOGS_JS)
            page.wait_for_timeout(SETTLE_MS // 2)
            views[view] = page.evaluate("(o) => window.__RHOPE_LAYOUT__.measure(o)", {"forced": mode == "forced"})
        return {"errors": sorted(set(errors)), "views": views}
    finally:
        ctx.close()


def audit_page(browser, slug: str, page_path: pathlib.Path, label: str,
               combos: tuple[tuple[int, str], ...] | None = None) -> tuple[list[str], dict]:
    """Measure one app page at every width and mode; return findings and its snapshot.

    Args:
        browser: a launched Playwright Chromium browser.
        slug: the app slug.
        page_path: the HTML page.
        label: the page name used in finding lines (a repository-relative path).
        combos: (width, mode) pairs to run; None runs WIDTHS x MODES.

    Returns:
        (finding lines, snapshot dict with sorted keys and no time stamps).
    """
    findings: list[str] = []
    snap: dict = {"page": label, "slug": slug, "views": {}, "pageErrors": {}}
    for width, mode in combos or tuple((w, m) for w in WIDTHS for m in MODES):
        key = _combo_key(width, mode)
        res = _measure_combo(browser, slug, page_path, width, mode)
        if res["errors"]:
            snap["pageErrors"][key] = res["errors"][:5]
        for view, meas in res["views"].items():
            for fail in meas.pop("fails", []):
                findings.append(f"{label} [{width}px/{mode}] {view}: {fail}")
            snap["views"].setdefault(view, {})[key] = meas
    return findings, snap


def write_snapshot(out_dir: pathlib.Path, snap: dict) -> pathlib.Path:
    """Write one app's snapshot as stable JSON (sorted keys, 2-space indent) and return its path.

    Args:
        out_dir: the snapshot folder.
        snap: the snapshot dict from audit_page.

    Returns:
        Path of the written layout-snapshot.json.
    """
    target = out_dir / snap["slug"] / SNAPSHOT_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(snap, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return target


def _launch(p):
    """Start headless Chromium, or return None when it cannot start (no browser installed)."""
    try:
        return p.chromium.launch(headless=True)
    except Exception as err:  # noqa: BLE001 - any launch error means the browser is not usable here
        print(f"note: Chromium did not start: {str(err).splitlines()[0][:160]}")
        return None


def run(root: pathlib.Path, targets: list[tuple[str, pathlib.Path]],
        out_dir: pathlib.Path) -> tuple[int, list[str], list[pathlib.Path]] | None:
    """Audit every target page; return None when Playwright or Chromium is missing (nothing measured).

    Args:
        root: repository root Path (finding lines name pages relative to it).
        targets: (slug, page) pairs.
        out_dir: the snapshot folder.

    Returns:
        (pages checked, finding lines, snapshot paths), or None when no browser ran.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    findings: list[str] = []
    written: list[pathlib.Path] = []
    with sync_playwright() as p:
        browser = _launch(p)
        if browser is None:
            return None
        try:
            for slug, page_path in targets:
                try:
                    label = page_path.relative_to(root).as_posix()
                except ValueError:
                    label = page_path.name
                f, snap = audit_page(browser, slug, page_path, label)
                findings.extend(f)
                written.append(write_snapshot(out_dir, snap))
        finally:
            browser.close()
    return len(targets), findings, written


# ---------------------------------------------------------------- self-test

FIXTURE_CSS = """.fx-wide { width: 3000px; height: 8px; }
.fx-top td { vertical-align: top; }
.fx-top td.col-actions { vertical-align: middle; }
.fx-switch { display: inline-block; width: 40px; height: 24px; border-radius: 12px; background: var(--usaf-track); }
.fx-switch > span { display: block; width: 16px; height: 16px; margin: 4px; border-radius: 8px; background: var(--usaf-ink); }
.bar-track { height: 8px; border-radius: 4px; background: var(--usaf-track); }
.bar-fill { display: block; width: 40%; height: 8px; border-radius: 4px; background: var(--usaf-info); }
@media (forced-colors: active) {
  .fx-nohc tr.is-selected { outline: 0 !important; box-shadow: none !important; }
  .fx-nohc tr.is-selected td { border-left: 0 !important; }
  .fx-switch.fx-noedge { border: 0 !important; }
}"""

FIXTURE_ROWS = """<tr class="{sel}"><td><span class="cell-main">Quarterly report{tall}</span><span class="cell-sub">Due 05 Dec 2026</span></td>
<td><span class="chip chip-warn">Needs review</span></td>
<td class="col-actions"><div class="row-actions"><button type="button" class="btn btn-sm">{a}</button>
<button type="button" class="btn btn-sm">Remove</button></div></td></tr>"""


def _fixture_body(fault: str) -> str:
    """Return the body of the self-test app: clean, or with one seeded fault.

    Args:
        fault: "" for the clean page, else one of overflow, uneven, width, centre, label, primary, selected, switch.

    Returns:
        The body HTML with two views (home and list).
    """
    rows = "".join(FIXTURE_ROWS.format(
        sel="is-selected" if i == 0 else "", tall="<br>second line<br>third line" if fault == "centre" and i == 1 else "",
        a="Open the whole record now" if fault == "width" and i == 1 else "Open") for i in range(3))
    sw_cls = "fx-switch fx-noedge" if fault == "switch" else "fx-switch"
    second_btn = ('<button type="button" class="btn btn-primary" id="btnFxTwo">Send</button>' if fault == "primary"
                  else '<button type="button" class="btn" id="btnFxTwo">Send</button>')
    row_btn = '<button type="button" class="btn btn-sm" id="btnFxFind">Find</button>' if fault == "uneven" else (
        '<button type="button" class="btn" id="btnFxFind">Find</button>')
    extra_input = '<input class="input" id="txtFxBare" placeholder="Name">' if fault == "label" else ""
    return f"""<section id="viewHome" class="view-section" data-view="home" aria-labelledby="fxHomeHead">
<div class="page-head"><div><h1 id="fxHomeHead">Fixture</h1><p class="page-sub">Layout self-test.</p></div>
<div class="page-actions"><button type="button" class="btn btn-primary" id="btnFxOne">Start</button>{second_btn}</div></div>
<div class="card"><div class="field-row">
<div class="field"><label for="txtFxA">Title</label><input class="input" id="txtFxA"></div>
<div class="field"><label for="selFxB">Status</label><select class="input" id="selFxB"><option>Open</option></select></div>
{row_btn}</div>{extra_input}
<div class="mt-16"><span id="lblFxSw">Send e-mail</span> <span class="{sw_cls}" role="switch" aria-checked="true"
 aria-labelledby="lblFxSw" tabindex="0"><span></span></span></div>
<div class="bar-track mt-16" role="progressbar" aria-label="Done" aria-valuenow="40"><span class="bar-fill"></span></div>
<div class="card-section"><span class="chip chip-info">Running</span> <span class="chip chip-skip">Skipped</span>
<button type="button" class="btn btn-skip" id="btnFxSkip">Skip</button></div>
<div class="card-section"><div class="edit-row">
<div class="field"><label for="txtFxE1">Office</label><input class="input" id="txtFxE1" value="XP"></div>
<div class="field"><label for="txtFxE2">Role</label><input class="input" id="txtFxE2" value="Reviewer"></div>
<div class="field"><label for="selFxE3">Action</label><select class="input" id="selFxE3"><option>Concur</option></select></div>
<div class="row-actions"><button type="button" class="btn btn-dangerline" id="btnFxRemove">Remove</button></div></div></div>
{'<div class="fx-wide"></div>' if fault == "overflow" else ""}</div></section>
<section id="viewList" class="view-section" data-view="list" hidden aria-labelledby="fxListHead">
<div class="page-head"><div><h1 id="fxListHead">List</h1><p class="page-sub">Rows with buttons.</p></div></div>
<div class="card"><table class="data-table{' fx-top' if fault == 'centre' else ''}{' fx-nohc' if fault == 'selected' else ''}">
<thead><tr><th>Item</th><th>Status</th><th class="col-actions">Actions</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>"""


def _build_fixture(root: pathlib.Path, fault: str) -> pathlib.Path:
    """Build the self-test app page under root with the kit shell and return its path.

    Args:
        root: an empty temporary folder.
        fault: the seeded fault ("" for the clean page).

    Returns:
        Path of the built app/fx.html.
    """
    src = root / "app/src"
    src.mkdir(parents=True, exist_ok=True)
    (root / ".check").write_text("ui-system: 2\n", encoding="utf-8")  # the fixture is on the layout system
    manifest = {"appName": "Fixture", "slug": "fx", "subtitle": "Layout test", "version": "v0.1.0", "output": "app/fx.html",
                "navItems": [{"id": "home", "label": "Home", "default": True}, {"id": "list", "label": "List"}]}
    (src / "fx.manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (src / "fx.css").write_text(FIXTURE_CSS, encoding="utf-8")
    (src / "fx.body.html").write_text(_fixture_body(fault), encoding="utf-8")
    (src / "fx.js").write_text("", encoding="utf-8")
    logo = root / "assets/logo"  # the fixture's own tutorial logos: an app repo has no kit docs/brand/marks/
    logo.mkdir(parents=True, exist_ok=True)
    for name in ("core-usaf-light.svg", "core-usaf.svg"):
        (logo / name).write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><rect width="8" height="8"/></svg>',
                                 encoding="utf-8")
    count, errors = build_app_html.process_repo(root, check_only=False)
    if count != 1 or errors:
        raise RuntimeError(f"fixture build failed: {errors}")
    return root / "app/fx.html"


FAULTS = (
    ("overflow", (1440, "light"), "horizontal overflow"),
    ("uneven", (1440, "light"), "uneven row"),
    ("width", (1440, "light"), "row buttons of unequal width"),
    ("centre", (1440, "light"), "not on the button centre line"),
    ("label", (1440, "light"), "without a visible label"),
    ("primary", (1440, "light"), "visible primary buttons"),
    ("selected", (1440, "forced"), "selected row without outline"),
    ("switch", (1440, "forced"), "switch without border"),
)


def _browser_checks() -> list[tuple[str, bool]] | None:
    """Run the clean fixture at every width and mode and each seeded fault once; None when Chromium is missing.

    Returns:
        (label, passed) pairs, or None when Playwright or Chromium is not available.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    checks: list[tuple[str, bool]] = []
    with sync_playwright() as p:
        browser = _launch(p)
        if browser is None:
            return None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                page = _build_fixture(pathlib.Path(tmp), "")
                found, snap = audit_page(browser, "fx", page, "app/fx.html")
                for line in found:
                    print("     clean fixture: " + line)
                checks.append(("clean fixture passes at 1440/720 x light/dark/forced", found == []))
                forced = snap["views"].get("list", {}).get("1440-forced", {})
                checks.append(("forced colors examined a selected row", forced.get("selectedRows", 0) >= 1))
                home_forced = snap["views"].get("home", {}).get("1440-forced", {})
                checks.append(("forced colors examined a switch and a progress bar",
                               home_forced.get("switches", 0) >= 1 and home_forced.get("progressBars", 0) >= 1))
                checks.append(("snapshot covers both views and 6 combos",
                               sorted(snap["views"]) == ["home", "list", "settings"]
                               and all(len(v) == 6 for v in snap["views"].values())))
            for fault, combo, needle in FAULTS:
                with tempfile.TemporaryDirectory() as tmp:
                    page = _build_fixture(pathlib.Path(tmp), fault)
                    found, _ = audit_page(browser, "fx", page, "app/fx.html", combos=(combo,))
                checks.append((f"catches {fault}: {needle}", any(needle in f for f in found)))
        finally:
            browser.close()
    return checks


def self_test() -> int:
    """Run the self-test: discovery and snapshot units always, the Chromium part when the browser starts.

    Returns:
        0 when every check passes, 1 otherwise.
    """
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app/src").mkdir(parents=True)
        (r / "app/src/demo.manifest.json").write_text(json.dumps({"slug": "demo", "output": "app/Demo.html"}), encoding="utf-8")
        (r / "app/Demo.html").write_text("<html></html>", encoding="utf-8")
        (r / "app/other.html").write_text("<html></html>", encoding="utf-8")
        checks.append(("discovery follows the manifest output", discover_targets(r) == [("demo", (r / "app/Demo.html").resolve())]))
        (r / "app/src/demo.manifest.json").unlink()
        checks.append(("discovery falls back to app/*.html", [s for s, _ in discover_targets(r)] == ["Demo", "other"]))
        snap = {"slug": "demo", "page": "app/Demo.html", "views": {"b": {"1440-light": {"z": 1, "a": 2}}, "a": {}}, "pageErrors": {}}
        p1 = write_snapshot(r / "out", snap).read_text(encoding="utf-8")
        p2 = write_snapshot(r / "out", json.loads(p1)).read_text(encoding="utf-8")
        checks.append(("snapshot is stable JSON with sorted keys", p1 == p2 and p1.index('"a"') < p1.index('"b"')))
    browser = _browser_checks()
    if browser is None:
        print("SKIP  browser part: " + MISSING_HINT)
    else:
        checks.extend(browser)
    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("ok   " if ok else "FAIL ") + label)
    print("APP LAYOUT TEST PASS" if not failed else f"APP LAYOUT TEST FAIL: {', '.join(failed)}")
    return 0 if not failed else 1


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run the self-test or the layout check.

    Args:
        argv: optional argument list in place of sys.argv[1:].

    Returns:
        Exit code: 0 on pass (or SKIP with --allow-missing), 1 on an enforced finding, 2 when no browser ran.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run the self-test")
    parser.add_argument("--file", type=pathlib.Path, default=None, help="check one HTML page")
    parser.add_argument("--out", type=pathlib.Path, default=None, help="snapshot folder (default: <git folder>/app-layout)")
    parser.add_argument("--allow-missing", action="store_true", help="SKIP (exit 0) when Playwright or Chromium is missing")
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=ROOT, help="repository root to check")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    root = args.root.resolve()
    try:
        enforced = ui_system_level(root) >= UI_SYSTEM_ENFORCED
    except ValueError as err:
        print(f"APP LAYOUT FAIL: {err}")
        return 1
    targets = discover_targets(root, args.file)
    if not targets:
        print("APP LAYOUT PASS: no app pages to check")
        return 0
    result = run(root, targets, (args.out or default_out_dir(root)).resolve())
    if result is None:
        if args.allow_missing:
            print("SKIP  app layout: " + MISSING_HINT)
            return 0
        print(f"APP LAYOUT SKIP: no browser, 0 pages measured ({MISSING_HINT})")
        return 2
    count, findings, written = result
    for line in findings:
        print(f"{'FAIL' if enforced else 'WARN'}  {line}")
    for path in written:
        print(f"snapshot: {path}")
    if findings and not enforced:
        print(f"note: {len(findings)} layout finding(s) are warnings here; `ui-system: 2` in .check makes them fail")
    if findings and enforced:
        print(f"APP LAYOUT FAIL: {len(findings)} finding(s) across {count} page(s)")
        return 1
    print(f"APP LAYOUT PASS: {count} page(s), {len(WIDTHS)} widths x {len(MODES)} colour modes, every view measured")
    return 0


if __name__ == "__main__":
    sys.exit(main())
