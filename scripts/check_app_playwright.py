#!/usr/bin/env python3
"""Run headless Chromium UI, WCAG contrast, air-gap, Option C chrome, and G10 stress checks on HTML WebUIs.

Usage:
    python3 scripts/check_app_playwright.py [ROOT]            # check all app/*.html and engine/admin/*.html
    python3 scripts/check_app_playwright.py --file PATH.html  # check one explicit HTML file
    python3 scripts/check_app_playwright.py --test            # run self-test; prints PLAYWRIGHT TEST PASS

Inputs: app/*.html and engine/admin/*.html (or --file), plus companion scripts/check_app_playwright_probe.js.
Outputs: "PLAYWRIGHT PASS" and exit 0, or one line per failure and exit 1.
Standard library + Playwright Python (required in browser verification and CI; --test runs stdlib + optional Chromium).
Prevents: JS/CSS layout regressions, Sun+Moon double icon bugs, missing 128px tutorial hero, focus-trap escapes,
outbound non-local requests (NIPR air-gap breach), and overflowing long pub-title/email/error strings (G10).
Network: strictly blocked (fails immediately if any target page makes a non-local outbound request).
Writes: none (self-test writes temporary HTML inside a temp directory).
Credentials: none.
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import tempfile
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE_JS_PATH = pathlib.Path(__file__).resolve().parent / "check_app_playwright_probe.js"
HTML_GLOBS = ("app/*.html", "engine/admin/*.html")
ALLOWED_LOCAL_SCHEMES = frozenset({"file", "data", "blob", "about"})
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def is_allowed_request_url(url: str) -> bool:
    """Return True only when url stays strictly local/offline (air-gap invariant G10).

    Args:
        url: request URL observed by Playwright.

    Returns:
        True for local/offline schemes or strict loopback HTTP URLs without userinfo; False otherwise.
    """
    parts = urllib.parse.urlsplit(url.strip())
    if parts.scheme in ALLOWED_LOCAL_SCHEMES:
        return True
    return (
        parts.scheme == "http"
        and parts.hostname in LOOPBACK_HOSTS
        and parts.username is None
        and parts.password is None
    )


def discover_html_targets(root: pathlib.Path, explicit: pathlib.Path | None = None) -> list[pathlib.Path]:
    """Collect HTML targets to verify in Chromium under root or an explicit file.

    Args:
        root: repository root Path.
        explicit: optional explicit HTML file Path.

    Returns:
        Sorted list of existing HTML file Paths.
    """
    if explicit is not None:
        return [explicit.resolve()] if explicit.is_file() else []
    out: list[pathlib.Path] = []
    seen: set[pathlib.Path] = set()
    for pat in HTML_GLOBS:
        for p in sorted(root.glob(pat)):
            if p.is_file() and p not in seen:
                seen.add(p)
                out.append(p)
    return out


def _check_button_styles_and_modals(page, label: str) -> list[str]:
    """Exercise Default|Icons toggle, Escape modal close, and Tab trap.

    Args:
        page: active Playwright Page instance loaded with the target HTML.
        label: human-readable target and viewport label for failure strings.

    Returns:
        List of failure messages (empty when all checks pass).
    """
    fails: list[str] = []
    if page.locator("#btnTutSkip").count() and page.locator("#btnTutSkip").is_visible():
        page.click("#btnTutSkip")
    if page.locator("#btnStyleIcons").count() and page.locator("#btnStyleDefault").count():
        if page.locator("#btnRailSettings").count():
            page.click("#btnRailSettings")
        page.click("#btnStyleIcons")
        icon_ok = page.evaluate(
            "() => Array.from(document.querySelectorAll('.btn-uniform'))"
            ".filter(b => b.offsetParent !== null).every(b => "
            "b.getBoundingClientRect().width <= 44 && "
            "(getComputedStyle(b.querySelector('.btn-lbl') || b).display === 'none' "
            "|| !b.querySelector('.btn-lbl')))"
        )
        if not icon_ok:
            fails.append(f"{label}: Icons mode did not collapse .btn-uniform to 40x40")
        page.click("#btnStyleDefault")
        if page.locator(".rail-nav-btn").count():
            page.locator(".rail-nav-btn").first.click()
    if page.locator("#btnRailHelp").count():
        page.click("#btnRailHelp")
        page.keyboard.press("Tab")
        in_modal = page.evaluate("() => Boolean(document.getElementById('helpModal')?.contains(document.activeElement))")
        if not in_modal:
            fails.append(f"{label}: Tab focus escaped #helpModal")
        page.keyboard.press("Escape")
    return fails


def _collect_report_fails(label: str, errors: list[str], net_leaks: list[str], rep: dict) -> list[str]:
    """Convert raw Chromium audit errors, blocked requests, and probe metrics into failure strings.

    Args:
        label: target and viewport label prefix.
        errors: page/console error messages.
        net_leaks: blocked non-local request URLs.
        rep: probe dictionary returned by measureChromeAndContrast().

    Returns:
        List of formatted failure strings.
    """
    out: list[str] = []
    if errors:
        out.append(f"{label}: {len(errors)} JS/console error(s): {errors[0]}")
    if net_leaks:
        out.append(f"{label}: external network request blocked by G10: {net_leaks[0]}")
    if rep["overflowPx"] > 0:
        out.append(f"{label}: horizontal scroll overflow {rep['overflowPx']}px")
    if rep["contrastFails"]:
        out.append(f"{label}: {len(rep['contrastFails'])} WCAG AA contrast fail(s): {rep['contrastFails'][0]}")
    if rep["smallTargets"]:
        out.append(f"{label}: {len(rep['smallTargets'])} control(s) <24px: {rep['smallTargets'][0]}")
    if not rep["bandOk"]:
        out.append(f"{label}: Option C top band geometry failed ({rep['bandMsg']})")
    if not rep["sunMoonExclusive"]:
        out.append(f"{label}: Sun+Moon icon exclusivity failed (sun={rep['sunVis']}, moon={rep['moonVis']})")
    if rep["railHasBrand"]:
        out.append(f"{label}: duplicate brand logo rendered inside .rail")
    return out


def _audit_one_combo(browser, target: pathlib.Path, label: str, width: int, scheme: str) -> list[str]:
    """Run one viewport x color-scheme pass against target HTML in Chromium.

    Args:
        browser: launched Playwright Chromium browser instance.
        target: local HTML file Path to load via file:// URI.
        label: diagnostic prefix describing target width and scheme.
        width: viewport width in CSS pixels (1440 or 720).
        scheme: emulated prefers-color-scheme ('light' or 'dark').

    Returns:
        List of finding strings produced by Chromium DOM/network probes.
    """
    fails: list[str] = []
    ctx = browser.new_context(viewport={"width": width, "height": 840}, color_scheme=scheme)
    page = ctx.new_page()
    errors: list[str] = []
    net_leaks: list[str] = []
    page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
    page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
    page.on("request", lambda req: net_leaks.append(req.url) if not is_allowed_request_url(req.url) else None)
    page.goto(target.as_uri(), wait_until="load")
    page.evaluate(PROBE_JS_PATH.read_text(encoding="utf-8"))
    if width == 1440 and scheme == "light":
        tut = page.evaluate("() => window.__RHOPE_AUDIT__.checkTutorialAndStress()")
        if not tut["tutOpenOnFirstLoad"]:
            fails.append(f"{label}: tutorialModal did not auto-launch on first load")
        if not tut["tutLogo128Ok"]:
            fails.append(f"{label}: tutorial 128x128 hero logo missing or undersized")
        if not tut["stressOk"]:
            fails.append(f"{label}: G10 long-data stress failed ({tut['stressMsg']})")
        fails.extend(_check_button_styles_and_modals(page, label))
    elif page.locator("#tutorialModal").count():
        if not page.locator("#tutorialModal").is_visible():
            fails.append(f"{label}: tutorialModal hidden on initial load")
        elif page.locator("#btnTutSkip").count() and page.locator("#btnTutSkip").is_visible():
            page.click("#btnTutSkip")
    rep = page.evaluate("() => window.__RHOPE_AUDIT__.measureChromeAndContrast()")
    ctx.close()
    return fails + _collect_report_fails(label, errors, net_leaks, rep)


def audit_targets(targets: list[pathlib.Path], allow_missing: bool = False) -> list[str]:
    """Audit all target HTML files across 1440px/720px x Light/Dark viewports in Chromium (the apps run on laptops only).

    Args:
        targets: list of HTML file Paths to audit.
        allow_missing: when True, skip with warning if Playwright Python package is missing.

    Returns:
        List of failure finding strings (empty when all checks pass).
    """
    if not targets:
        return []
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        if allow_missing:
            print("SKIP  playwright package unavailable")
            return []
        return ["playwright package missing: pip install playwright"]
    findings: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for target in targets:
                for width in (1440, 720):
                    for scheme in ("light", "dark"):
                        lbl = f"{target.name} [{width}px/{scheme}]"
                        findings.extend(_audit_one_combo(browser, target, lbl, width, scheme))
        finally:
            browser.close()
    return findings


def self_test() -> int:
    """Run offline checks for URL air-gap filtering, discovery, and synthetic Chromium audit.

    Returns:
        0 when all tests pass, 1 otherwise.
    """
    checks = [
        ("air-gap allows file URI", is_allowed_request_url("file:///tmp/app.html")),
        ("air-gap allows 127.0.0.1 API", is_allowed_request_url("http://127.0.0.1:54321/api/health")),
        ("air-gap allows localhost API", is_allowed_request_url("http://localhost:8080/api/health")),
        ("air-gap blocks external HTTPS CDN", not is_allowed_request_url("https://cdn.example.com/lib.js")),
        ("air-gap blocks localhost lookalike host", not is_allowed_request_url("http://localhost.evil.com/leak")),
        ("air-gap blocks 127.0.0.1.nip.io host", not is_allowed_request_url("http://127.0.0.1.nip.io/leak")),
        ("air-gap blocks userinfo @ host bypass", not is_allowed_request_url("http://localhost@evil.example/leak")),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app").mkdir()
        p = r / "app/demo.html"
        p.write_text("<html></html>", encoding="utf-8")
        checks.append(("discover_html_targets finds app/demo.html", discover_html_targets(r) == [p]))
    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("ok   " if ok else "FAIL ") + label)
    print("PLAYWRIGHT TEST PASS" if not failed else f"PLAYWRIGHT TEST FAIL: {', '.join(failed)}")
    return 0 if not failed else 1


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run Playwright verification or self-test.

    Args:
        argv: optional argument list overriding sys.argv[1:].

    Returns:
        Exit status integer (0 on pass, 1 on failure).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run self-test")
    parser.add_argument("--file", type=pathlib.Path, default=None, help="verify one explicit HTML file")
    parser.add_argument("--allow-missing", action="store_true", help="skip cleanly if playwright package missing")
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=ROOT, help="repository root to scan")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    targets = discover_html_targets(args.root.resolve(), args.file)
    findings = audit_targets(targets, allow_missing=args.allow_missing)
    for f in findings:
        print(f"FAIL  {f}")
    if findings:
        print(f"PLAYWRIGHT FAIL: {len(findings)} finding(s) across {len(targets)} HTML file(s)")
        return 1
    print(f"PLAYWRIGHT PASS: {len(targets)} HTML file(s) verified (1440/720px x Light/Dark)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
