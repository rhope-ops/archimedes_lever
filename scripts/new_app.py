#!/usr/bin/env python3
"""Scaffold a Day-0 compliant DoD365 Rhope-Ops application repository from kit defaults.

Usage:
    python3 scripts/new_app.py --name "App" --slug app --prefix APP --subtitle "Workspace" --out /path/to/repo
    python3 scripts/new_app.py --test

Prevents: New app repos starting with duplicated HTML/WebBridge/bundler boilerplate or failing fleet gates.
Network: none.
Writes: Target repository directory when --out is given (self-test writes temporary folders only).
Credentials: none.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
KIT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import build_teams_card  # noqa: E402
import check_fleet_reuse  # noqa: E402
import check_instructions  # noqa: E402
import nipr_guard  # noqa: E402
import readme_script_check  # noqa: E402
import sync_baseline as sb  # noqa: E402
import usaf_palette  # noqa: E402

# The UI-check files of kit v2.2.0 (usaf_palette.py, build_teams_card.py, the TEAMS_CARD.md template, usaf.json/css,
# tiles.json) are not copied: an app runs the copies its Anax lock pins. This script uses the kit's own copies.
KIT_TEMPLATE = KIT_ROOT / "docs/templates/TEAMS_CARD.md"
KIT_SYNC_FILES = tuple(dict.fromkeys((
    *sb.COPY_FILES,
    "docs/standards/fleet-modules.md",
    "scripts/anax_stub.py",
    "scripts/check_fleet_reuse.py",
    "scripts/nipr_guard.py",
    "scripts/schima_stub.py",
)))

# The Anax page assembler reads the app's own marks only (app/src/marks/<mark>/, assets/logo/, assets/; decision 2A):
# the 2 tutorial logos (usaf-light, usaf) and the favicon (app-blue) must be there.
TILE_SUFFIXES = (
    "usaf-light.svg",
    "usaf.svg",
    "app-blue.svg",
    "app-white.svg",
    "app-element-blue.svg",
    "app-element-white.svg",
    "app-hc-black.svg",
    "app-hc-white.svg",
)


def _write_text(path: pathlib.Path, content: str) -> None:
    """Create parent directories and write UTF-8 text to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _copy_kit_assets(dest: pathlib.Path, mark: str) -> None:
    """Copy synced kit baseline scripts, templates, standards, and mark SVGs to dest.

    Args:
        dest: generated repository root Path.
        mark: Greek mark folder name under docs/brand/marks/ (e.g., alpha).

    Returns:
        None.
    """
    for rel in KIT_SYNC_FILES:
        src = KIT_ROOT / rel
        if not src.is_file():
            continue
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = src.read_text(encoding="utf-8")
        if rel not in sb.NO_OWNER_RENAME:
            text = sb.apply_owner(text, sb.BASELINE_OWNER)
        dst.write_text(text, encoding="utf-8")
    mark_dir = KIT_ROOT / "docs/brand/marks" / mark
    for suffix in TILE_SUFFIXES:
        src_svg = mark_dir / f"{mark}-{suffix}"
        if src_svg.is_file():
            dst_svg = dest / "assets/logo" / src_svg.name
            dst_svg.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_svg, dst_svg)


def _render_agents(name: str, repo_slug: str, subtitle: str) -> str:
    """Render filled AGENTS.md from kit baseline keeping fleet-first Default 2.

    Args:
        name: display product name.
        repo_slug: GitHub owner/repo string.
        subtitle: short workspace description.

    Returns:
        Complete filled AGENTS.md text.
    """
    base_text = (KIT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    args = argparse.Namespace(
        name=name, repo=repo_slug, purpose=f"{name}: {subtitle}.", timezone="America/Chicago", short_name=name
    )
    stub_proj = "\n## Project rules\n\n- **Central log:** `log/LOG.md` in `rhope-ops/logs`, Project `" + name + "`.\n"
    rendered = sb.build_agents(base_text, stub_proj, args, sb.BASELINE_OWNER)
    return sb.apply_dod(sb.apply_tier(rendered, "full"), True)


def _build_bundles_doc(cfg: dict[str, str], paste_rel: str) -> dict:
    """Build UI-9/UI-10/UI-15 compliant paste_bundles.json dict for cfg.

    Args:
        cfg: application config dictionary with name, camel, slug, prefix, subtitle, mark, repo.
        paste_rel: relative path to the primary R01 paste bundle stub.

    Returns:
        JSON-serializable paste_bundles dictionary.
    """
    wb_file = f"{cfg['camel']}-WebBridge.ps1"
    un_file = f"{cfg['camel']}-Uninstall.ps1"
    return {
        "application": {
            "name": cfg["name"], "displayName": cfg["name"], "productName": cfg["name"],
            "subtitle": cfg["subtitle"], "slug": cfg["slug"], "prefix": cfg["prefix"],
            "repo": cfg["repo"], "folder": cfg["camel"], "mark": cfg["mark"],
        },
        "bundles": [{
            "out": paste_rel, "round": "R01", "title": f"{cfg['name']} 0.1.0 — {cfg['subtitle']} Setup",
            "files": [{"src": f"scripts/gov/{wb_file}"}, {"src": f"scripts/gov/{un_file}"}],
            "steps": [{"name": "T01 Workspace r1", "label": "Launch Workspace", "script": wb_file, "default": True}],
            "apps": [
                {
                    "name": f"{cfg['name']} Workspace", "mode": "deploy",
                    "start": wb_file, "uninstall": un_file,
                    "summary": f"Install and launch {cfg['name']} desk.", "steps": ["T01 Workspace r1"],
                },
                {
                    "name": f"{cfg['name']} E2E Round", "mode": "test",
                    "summary": f"Verify {cfg['name']} starter round end-to-end.", "steps": ["T01 Workspace r1"],
                },
            ],
        }],
    }


def _resolve_anax_lock(cfg: dict[str, str]) -> dict | None:
    """Resolve real Anax lock metadata from explicit flags or sibling anax checkout; return None when unpinned.

    Args:
        cfg: normalized app config dict optionally holding anax_commit and anax_sha256.

    Returns:
        Validated anax.lock.json dictionary when pinned, or None when unpinned.
    """
    import hashlib
    commit = cfg.get("anax_commit", "").strip()
    sha256 = cfg.get("anax_sha256", "").strip()
    if commit and sha256:
        return {"repo": "rhope-ops/anax", "commit": commit, "files": [{"path": "tools/anax_app.py", "sha256": sha256}]}
    sibling = KIT_ROOT.parent / "anax"
    tool = sibling / "tools/anax_app.py"
    if (sibling / ".git").exists() and tool.is_file():
        head = sb.git("rev-parse", "HEAD", cwd=sibling)
        files = [{"path": "tools/anax_app.py", "sha256": hashlib.sha256(tool.read_bytes()).hexdigest()}]
        api = sibling / check_fleet_reuse.API_PATH  # FR-6 reads the locked copy (engine-v88 or later has it)
        if api.is_file():
            files.append({"path": check_fleet_reuse.API_PATH, "sha256": hashlib.sha256(api.read_bytes()).hexdigest()})
        return {"repo": "rhope-ops/anax", "commit": head, "files": files}
    return None


def _write_meta_and_workflows(dest: pathlib.Path, cfg: dict[str, str]) -> None:
    """Write VERSION, .check, AGENTS.md, workflows, and Anax lock/bundle metadata.

    Args:
        dest: target repository root Path.
        cfg: dictionary containing name, camel, slug, prefix, subtitle, mark, repo, kit_tag.

    Returns:
        None.
    """
    paste_rel = f"paste/{cfg['camel']}.txt"
    _write_text(dest / "VERSION", "0.1.0\n")
    _write_text(
        dest / ".check",
        "profile: dod\ndod-security: on\nnipr-safe: on\nreadme-scripts: 1 relative\n"
        "audit-instructions: README.md\naudit-instructions: go.md\n",
    )
    _write_text(dest / "AGENTS.md", _render_agents(cfg["name"], cfg["repo"], cfg["subtitle"]))
    check_tpl = (KIT_ROOT / "docs/templates/workflows/check.yml").read_text(encoding="utf-8")
    ps51_tpl = (KIT_ROOT / "docs/templates/workflows/ps51.yml").read_text(encoding="utf-8")
    pin = re.compile(r"(/\.github/workflows/[\w.-]+\.ya?ml)@\S+")  # the kit workflow ref of each "uses:" line
    _write_text(dest / ".github/workflows/check.yml", pin.sub(rf"\1@{cfg['kit_tag']}", check_tpl))
    _write_text(dest / ".github/workflows/ps51.yml", pin.sub(rf"\1@{cfg['kit_tag']}", ps51_tpl))
    lock_doc = _resolve_anax_lock(cfg)
    if lock_doc is not None:
        _write_text(dest / "scripts/anax.lock.json", json.dumps(lock_doc, indent=2) + "\n")
    _write_text(dest / "scripts/paste_bundles.json", json.dumps(_build_bundles_doc(cfg, paste_rel), indent=2) + "\n")
    _write_text(
        dest / paste_rel,
        f"# {cfg['name']} R01 paste bundle stub (built via python3 scripts/anax_stub.py build)\nWrite-Host '{cfg['name']} R01 ready'\n",
    )


def _write_ps_wrappers(dest: pathlib.Path, cfg: dict[str, str]) -> None:
    """Write thin WebBridge wrapper, Two-Lock Uninstall wrapper, and G13 smoke test.

    Args:
        dest: target repository root Path.
        cfg: application config dictionary containing name and camel keys.

    Returns:
        None.
    """
    wb_ps1 = (
        f"# Thin {cfg['name']} WebBridge wrapper calling shared Anax Start-AnaxWebBridge.\n"
        f"# Network: localhost loopback only via Anax engine (Anax-WebBridge.ps1).\n"
        f"# Writes: app config via Anax 19-shared-config.ps1.\n"
        f"# Credentials: ephemeral X-Anax-Token managed by Anax.\n"
        f"function Start-{cfg['camel']}Bridge {{\n"
        f"    <#\n    .SYNOPSIS\n    Start the {cfg['name']} desktop WebUI via shared Start-AnaxWebBridge.\n    #>\n"
        f"    param([Parameter(Mandatory = $true)][string]$HtmlPath)\n"
        f"    Start-AnaxWebBridge -AppName '{cfg['name']}' -HtmlPath $HtmlPath\n"
        f"}}\n"
    )
    un_ps1 = (
        f"# {cfg['name']} Two-Lock uninstall wrapper calling Anax Test-AnaxUninstallLocks.\n"
        f"function Invoke-{cfg['camel']}Uninstall {{\n"
        f"    <#\n    .SYNOPSIS\n    Verify Two-Lock authorization before removing {cfg['name']} artifacts.\n    #>\n"
        f"    param(\n"
        f"        [Parameter(Mandatory = $true)][string]$Base,\n"
        f"        [Parameter(Mandatory = $true)][string]$SiteUrl\n"
        f"    )\n"
        f"    if (([string]$env:ANAX_MODE).Trim().ToLowerInvariant() -ne 'uninstall') {{\n"
        f"        throw 'Lock 1 failed: ANAX_MODE must be set to uninstall.'\n"
        f"    }}\n"
        f"    $res = Test-AnaxUninstallLocks -Base $Base -Prefix '{cfg['prefix']}' -SiteUrl $SiteUrl\n"
        f"    if (-not $res.Ok) {{ throw $res.Reason }}\n"
        f"}}\n"
    )
    wb_rel = f"../scripts/gov/{cfg['camel']}-WebBridge.ps1"
    smoke_ps1 = (
        f"# G13 WebBridge smoke test for {cfg['name']}.\n$errs = $null\n"
        f"$wb = Join-Path $PSScriptRoot '{wb_rel}'\n"
        f"$null = [System.Management.Automation.Language.Parser]::ParseFile($wb, [ref]$null, [ref]$errs)\n"
        f"if (@($errs).Count -gt 0) {{ throw $errs[0].Message }}\n"
        f"$anaxContract = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'anax/tests/webbridge_contract.ps1'\n"
        f"if (Test-Path -LiteralPath $anaxContract) {{\n    & powershell.exe -NoProfile -NonInteractive -File $anaxContract\n"
        f"    if ($LASTEXITCODE) {{ throw 'the Anax WebBridge contract failed' }}\n"
        f"}} else {{ Write-Host 'SKIP  the Anax WebBridge contract: no anax folder beside this repo' }}\n"
        f"Write-Host 'WEBBRIDGE SMOKE PASS'\n"
    )
    _write_text(dest / f"scripts/gov/{cfg['camel']}-WebBridge.ps1", wb_ps1)
    _write_text(dest / f"scripts/gov/{cfg['camel']}-Uninstall.ps1", un_ps1)
    _write_text(dest / "tests/webbridge_smoke.ps1", smoke_ps1)


def _write_docs_and_ps(dest: pathlib.Path, cfg: dict[str, str]) -> None:
    """Write STE-compliant README.md, go.md, thin WebBridge/Uninstall PS scripts, and G13 smoke test.

    Args:
        dest: target repository root Path.
        cfg: dictionary containing name, camel, slug, prefix, subtitle, mark, repo, kit_tag.

    Returns:
        None.
    """
    paste_file = f"{cfg['camel']}.txt"
    readme = (
        f"# {cfg['name']}\n\n<!-- site:intro -->{cfg['subtitle']}.<!-- /site:intro -->\n\n"
        f"[**Open the script**](paste/{paste_file})\n\n"
        f"The steps to run it are at the top of the script. For the step-by-step test round, open [go.md](go.md).\n\n"
        f"## Quick start\n\n"
        f"1. Copy the text from the open script.\n"
        f"2. Open Windows PowerShell ISE on your work computer.\n"
        f"3. Paste the text into Windows PowerShell ISE, then press F5.\n"
        f"4. Follow the steps in the window.\n\n"
        f"> Have concerns? Ask in the Teams channel **Rhope-Ops**.\n"
    )
    go_md = (
        f"# {cfg['name']} Quick Steps\n\n"
        f"Script link: [paste/{paste_file}](paste/{paste_file}).\n\n"
        f"1. Copy the script text.\n"
        f"2. Run the script in Windows PowerShell.\n"
        f"3. Review the workspace window and close it when done.\n"
    )
    _write_text(dest / "README.md", readme)
    _write_text(dest / "go.md", go_md)
    _write_ps_wrappers(dest, cfg)


def _write_app_src(dest: pathlib.Path, cfg: dict[str, str]) -> None:
    """Create starter app/src/<slug>.* source files and the Teams card; the HTML page comes from the Anax assembler.

    Args:
        dest: target repository root Path.
        cfg: dictionary containing name, camel, slug, prefix, subtitle, mark, repo, kit_tag.

    Returns:
        None.
    """
    slug = cfg["slug"]
    manifest = {
        "appName": cfg["name"], "slug": slug, "subtitle": cfg["subtitle"],
        "version": "v0.1.0", "mark": cfg["mark"], "output": f"app/{slug}.html",
        "includeZipStore": True, "railStatus": "Ready",
        "navItems": [{"id": "home", "label": "Workspace", "default": True}],
        "tutorialSteps": [
            {"view": "home", "heading": f"This is {cfg['name']}.", "body": f"{cfg['subtitle']}. Review workspace tasks here.", "hint": "Workspace active."},
            {"view": "settings", "heading": "Configure Settings", "body": "Adjust color theme, button style, and site prefix.", "hint": "Settings panel open."},
        ],
    }
    _write_text(dest / f"app/src/{slug}.manifest.json", json.dumps(manifest, indent=2) + "\n")
    _write_text(dest / f"app/src/{slug}.css", ".starter-grid { display: grid; gap: 16px; }\n")
    body = (
        f'<section id="viewHome" class="view-section" data-view="home" aria-labelledby="homeHeading">\n'
        f'  <div class="page-head"><div><h1 id="homeHeading">{cfg["name"]}</h1>'
        f'<p class="page-sub">{cfg["subtitle"]}</p></div>'
        f'<div class="btn-row"><button type="button" class="btn btn-primary btn-uniform" id="btnStarterRun" aria-label="Run action">'
        f'<svg viewBox="0 0 24 24" aria-hidden="true"><polygon points="5 3 19 12 5 21 5 3"/></svg>'
        f'<span class="btn-lbl">Run</span></button></div></div>\n'
        f'  <div class="card"><h2 class="card-title">Overview</h2>'
        f'<p class="hint">Manage {cfg["subtitle"].lower()} tasks in this workspace.</p></div>\n'
        f'</section>\n'
    )
    _write_text(dest / f"app/src/{slug}.body.html", body)
    _write_text(dest / f"app/src/{slug}.js", "(function () {\n  'use strict';\n})();\n")
    card_text = build_teams_card.render_teams_card(dest, template_path=KIT_TEMPLATE)
    _write_text(dest / "docs/TEAMS_CARD.md", card_text)


def scaffold_app(cfg: dict[str, str], dest: pathlib.Path) -> pathlib.Path:
    """Generate a complete starter repository under dest from cfg settings.

    Args:
        cfg: normalized app config dict (name, camel, slug, prefix, subtitle, mark, repo, kit_tag).
        dest: destination repository directory to create/populate.

    Returns:
        Resolved Path to the generated repository root.
    """
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    _copy_kit_assets(dest, cfg["mark"])
    _write_meta_and_workflows(dest, cfg)
    _write_docs_and_ps(dest, cfg)
    _write_app_src(dest, cfg)
    sb.write_lock(KIT_ROOT, dest, KIT_SYNC_FILES, sb.COPY_FILES)
    return dest


def _validate_generated_repo(dest: pathlib.Path) -> None:
    """Run the kit's static, reuse, instructions, card and NIPR checks on dest (the page and UI checks are Anax's).

    Args:
        dest: generated repository root Path.

    Returns:
        None. Raises AssertionError when any gate fails.
    """
    assert (dest / "scripts/check_content.py").is_file(), "check_content.py missing for check.sh"
    assert (dest / "scripts/check_content_scan.py").is_file(), "check_content_scan.py missing for check.sh"
    lock_lines, lock_bad = sb.check_lock.verify(dest)
    assert not lock_bad, f"check_lock.verify failed: {lock_lines}"
    assert usaf_palette.run(KIT_ROOT, write=False, app_root=dest) == 0, "usaf_palette failed"
    # A seed lock (_resolve_anax_lock) has no warm cache: FR-6 reads the sibling anax checkout through ANAX_DIR, as a
    # developer with that checkout runs it. A sibling older than engine-v88 has no fleet-api.json: then the one FR-6
    # finding is the seed lock's own "relock" finding, which the scaffold output names (NEXT line).
    sibling = KIT_ROOT.parent / "anax"
    has_lock = (dest / "scripts/anax.lock.json").is_file()
    use_sibling = has_lock and (sibling / check_fleet_reuse.API_PATH).is_file()
    saved = os.environ.get("ANAX_DIR")
    if use_sibling:
        os.environ["ANAX_DIR"] = str(sibling)
    try:
        _, fr_findings = check_fleet_reuse.scan_repo(dest)
    finally:
        if use_sibling:
            os.environ.pop("ANAX_DIR", None)
            if saved is not None:
                os.environ["ANAX_DIR"] = saved
    if has_lock and not use_sibling:
        relock = [f for f in fr_findings if f.startswith("[FR-6] scripts/anax.lock.json does not list")]
        assert len(relock) == 1, f"seed lock without fleet-api.json: expected 1 relock finding, got {fr_findings}"
        fr_findings = [f for f in fr_findings if f not in relock]
    assert not fr_findings, f"check_fleet_reuse findings: {fr_findings}"
    _, rs_findings = readme_script_check.check(dest)
    assert not rs_findings, f"readme_script_check findings: {rs_findings}"
    want_card = build_teams_card.render_teams_card(dest, template_path=KIT_TEMPLATE)
    assert (dest / "docs/TEAMS_CARD.md").read_text(encoding="utf-8") == want_card, "TEAMS_CARD mismatch"
    rules = check_instructions.load_rules(check_instructions.load_local(dest))
    for doc in ("README.md", "go.md"):
        doc_hits = check_instructions.check_file(doc, (dest / doc).read_text(encoding="utf-8"), rules)
        assert not doc_hits, f"instructions findings in {doc}: {doc_hits}"
    scan_paths = [
        rel
        for p in dest.rglob("*")
        if p.is_file() and nipr_guard.should_scan(rel := p.relative_to(dest).as_posix())
    ]
    nipr_hits = nipr_guard.scan_repo(dest, scan_paths)
    assert not nipr_hits, f"nipr_guard findings: {nipr_hits}"


def _run_self_tests() -> int:
    """Scaffold a synthetic repository in a temp dir and validate every fleet gate.

    Returns:
        Exit code 0 on pass.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        dest = pathlib.Path(tmpdir) / "starter_demo"
        cfg = {
            "name": "Demo", "camel": "Demo", "slug": "demo", "prefix": "DEMO",
            "subtitle": "Starter Workspace", "mark": "alpha", "repo": "rhope-ops/demo", "kit_tag": "v0.0.0-test",
        }
        scaffold_app(cfg, dest)
        _validate_generated_repo(dest)
        # The marks the Anax page assembler needs are where it reads them (assets/logo/), and no kit shell copy is left.
        for name in ("alpha-usaf-light.svg", "alpha-usaf.svg", "alpha-app-blue.svg"):
            assert (dest / "assets/logo" / name).is_file(), f"assets/logo/{name} missing"
        assert not (dest / "docs/templates/app-shell").exists() and not (dest / "scripts/build_app_html.py").exists()
        for rel in ("scripts/usaf_palette.py", "scripts/build_teams_card.py", "docs/brand/usaf.json", "docs/brand/tiles.json"):
            assert not (dest / rel).exists(), f"{rel}: a kit v2.2.0 UI-check file was copied into the new app"
        # The generated callers pin the given tag on every kit workflow (the templates hold kit_tag; re-review of #402).
        for wf in ("check.yml", "ps51.yml"):
            text = (dest / ".github/workflows" / wf).read_text(encoding="utf-8")
            assert "@v0.0.0-test" in text and "@TODO-TAG" not in text, f"{wf}: the kit tag was not written"
        lock_file = dest / "scripts/anax.lock.json"
        if lock_file.is_file():
            lock_data = json.loads(lock_file.read_text(encoding="utf-8"))
            assert lock_data.get("commit") != "a" * 40, "dummy anax.lock.json commit emitted"
    print("NEW APP TEST PASS")
    return 0


def default_kit_tag() -> str:
    """Return the kit tag from the kit's kit.config.json "kit_tag" (its one home), or "" where the file is missing."""
    path = KIT_ROOT / "kit.config.json"
    if not path.is_file():
        return ""
    return str(json.loads(path.read_text(encoding="utf-8")).get("kit_tag") or "")


def main(argv: list[str] | None = None) -> int:
    """Parse CLI flags and run either Day-0 scaffolding or built-in self-test.

    Args:
        argv: optional argument list overriding sys.argv[1:].

    Returns:
        Process exit status 0 on success.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name", help="Display app name (e.g., Helios)")
    parser.add_argument("--slug", help="Lowercase HTML/CSS/JS slug (e.g., helios)")
    parser.add_argument("--prefix", help="Uppercase bundle prefix (e.g., HELIOS)")
    parser.add_argument("--subtitle", default="Workspace Console", help="Short subtitle shown in top band")
    parser.add_argument("--mark", default="alpha", help="Brand mark folder under docs/brand/marks/")
    parser.add_argument("--repo", help="GitHub owner/repo (default: rhope-ops/<slug>)")
    parser.add_argument("--kit-tag", default=default_kit_tag(),
                        help='Reusable workflow pin tag (default: kit.config.json "kit_tag")')
    parser.add_argument("--anax-commit", default="", help="Optional pinned rhope-ops/anax commit SHA")
    parser.add_argument("--anax-sha256", default="", help="Optional SHA-256 of locked tools/anax_app.py")
    parser.add_argument("--out", type=pathlib.Path, help="Output directory for generated repository")
    parser.add_argument("--test", action="store_true", help="Run Day-0 starter self-test")
    args = parser.parse_args(argv)
    if args.test:
        return _run_self_tests()
    if not args.name or not args.out:
        parser.error("--name and --out are required unless --test is passed")
    if not args.kit_tag or args.kit_tag == "TODO-TAG":
        parser.error('no kit tag: kit.config.json "kit_tag" is not set yet (TODO-TAG until the Administrator sets it); '
                     "pass --kit-tag")
    slug = (args.slug or re.sub(r"[^a-z0-9]+", "-", args.name.lower()).strip("-"))
    camel = re.sub(r"[^A-Za-z0-9]", "", args.name.title()) or "App"
    cfg = {
        "name": args.name.strip(),
        "camel": camel,
        "slug": slug,
        "prefix": (args.prefix or slug.upper()),
        "subtitle": args.subtitle.strip(),
        "mark": args.mark.strip(),
        "repo": args.repo or f"rhope-ops/{slug}",
        "kit_tag": args.kit_tag,
        "anax_commit": args.anax_commit,
        "anax_sha256": args.anax_sha256,
    }
    scaffold_app(cfg, args.out)
    if not (args.out / "scripts/anax.lock.json").is_file():
        print("NOTE: scripts/anax.lock.json omitted (unpinned); run anax_stub.py lock after Anax sync.")
    print("NEXT: python3 scripts/anax_stub.py lock engine-v<N> (an engine release that locks the page assembler and "
          "docs/standards/fleet-api.json: engine-v88 or later; until then check.sh 'fleet reuse' fails FR-6), then "
          "python3 scripts/anax_stub.py html and python3 scripts/anax_stub.py ui")
    print(f"SCAFFOLD PASS: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
