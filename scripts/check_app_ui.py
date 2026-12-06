#!/usr/bin/env python3
"""Check Rhope-Ops HTML apps and paste manifests against docs/standards/app-ui-standard.md.

Usage:
    python3 scripts/check_app_ui.py [ROOT]   # scan app/*.html, engine/admin/*.html, and scripts/paste_bundles.json
    python3 scripts/check_app_ui.py --test   # run self-test; prints APP UI TEST PASS

Checks enforced (docs/standards/app-ui-standard.md):
  HTML (app/*.html, engine/admin/*.html):
    UI-1. Zero raw emojis or literal X characters inside <button> text (use SVGs).
    UI-2. Zero keyboard-shortcut suffixes ((Esc), (Enter), (F1)..(F12), (Ctrl+...)) in <button> text.
    UI-3. Never label a Close button 'Close' prefixed with an X mark ('✕ Close' / '× Close').
    UI-4. No 'Offline mode' standalone banner text (use the desktop-shortcut banner, DEC 20).
    UI-5. Sun/Moon specificity guard: .rail-icon-btn svg { display: block } cannot override .ico-sun { display: none }.
    UI-6. Option C top band: .app-top-band required with zero floating position:fixed close buttons.
    UI-7. Anti-sprawl caps: max 4 buttons per action bar; max 1 primary blue button per card/modal footer/action bar.
    UI-8. First-run tutorial present with a full-size 128px app logo.
    UI-11. Zero native disabled attributes / .disabled = assignments (use aria-disabled='true', DEC 24).
    UI-12. Zero inline on* attributes interpolating ${esc(...)} XSS vectors (use data-* delegation).
    UI-13. Reduced motion (@media (prefers-reduced-motion: reduce)), #mainContent skip link, no --chip standalone banner.
    UI-14. Canonical data-button-style root attribute (never data-btn-style).
  Manifest & round docs (scripts/paste_bundles.json, README.md, go.md):
    UI-9. At least one mode='deploy' app entry with non-empty start and uninstall scripts (object root required).
    UI-10. E2E mode='test' rounds do not default Audit Site / Flow Prep / Flow Import steps to default=false.
    UI-15. README.md and go.md reference exact declared paste/<slug>.txt bundles without stale paste/*.txt paths.

Standard library only.
Prevents: recurring UX/UI drift (duplicate buttons, emoji buttons, shortcut labels, floating X, tiny tutorial logos,
missing deploy entries, stale round links, or skipped E2E steps) across current and future Rhope-Ops apps.
Network: none.
Writes: none (self-test writes temporary folders only).
Credentials: none.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent

HTML_GLOBS = ("app/*.html", "engine/admin/*.html")
RE_EMOJI_IN_BTN = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2190-\u21FF\u25B2\u25B6\u25BC\u2B07\u2715-\u2718]|(?<!\d)\u00D7(?!\d)"
)
RE_SHORTCUT_IN_BTN = re.compile(r"\(\s*(?:Esc|Enter|F(?:1[0-2]|[1-9])|Ctrl\+[A-Za-z0-9,./+-]+|Alt\+[A-Za-z0-9]+)\s*\)", re.I)
RE_BAD_CLOSE_LABEL = re.compile(r"(?i)^[✕×x]\s*close$|^close\s*\(\s*esc\s*\)$")
RE_OFFLINE_MODE = re.compile(r"(?i)\boffline\s+mode\b")
RE_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
RE_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)
RE_SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>(.*?)</script>", re.I | re.S)
RE_JS_BUTTON = re.compile(r"<button\b([^>]*)>(.*?)</button>", re.I | re.S)
RE_TAG = re.compile(r"<[^>]+>")
RE_RAIL_SVG_BLOCK = re.compile(r"\.rail-icon-btn\s+svg[^{]*\{[^}]*display\s*:\s*block", re.I | re.S)
RE_SCOPED_SUN_HIDE = re.compile(r"\.rail-icon-btn\s+(?:svg)?\.ico-sun[^{]*\{[^}]*display\s*:\s*none", re.I | re.S)
RE_FIXED_CLOSE = re.compile(
    r"(?:#btnClose|\.close-btn|\.win-close|\.end-session-btn)[^{]*\{[^}]*position\s*:\s*fixed", re.I | re.S
)
RE_TUTORIAL_REF = re.compile(r"(?i)\b(?:openTutorial|tutorialModal|tutOverlay|tut-modal|tutModal|tourModal)\b")
RE_TUTORIAL_LOGO_128 = re.compile(
    r"(?i)(?:(?:tut|tour)[a-z0-9_-]*logo[^{]*\{[^}]*(?:width|height)\s*:\s*128px"
    r"|<img\b[^>]*\bclass\s*=\s*['\"][^'\"]*(?:tut|tour)[a-z0-9_-]*logo[^'\"]*['\"][^>]*(?:128px|width\s*=\s*['\"]128['\"])"
    r"|<img\b[^>]*(?:128px|width\s*=\s*['\"]128['\"])[^>]*\bclass\s*=\s*['\"][^'\"]*(?:tut|tour)[a-z0-9_-]*logo[^'\"]*['\"]"
    r"|(?:tut|tour)[a-z0-9_-]*logo[^>]*width\s*=\s*['\"]128['\"])",
    re.S,
)
RE_CORE_E2E_STEP = re.compile(r"(?i)\b(?:audit\s+site|prepare\b.*\bflows?|import\b.*\bflows?|provision\b.*\bsite)\b")
RE_JS_DISABLED_ASSIGN = re.compile(r"(?m)\.disabled\s*=\s*(?!=)[^;\n]+")
RE_ON_ATTR_XSS = re.compile(r"""(?i)\bon[a-z]+\s*=\s*(["'])(?:(?!\1).)*\$\{\s*esc\s*\(""")
RE_DATA_BTN_STYLE_DRIFT = re.compile(r"\bdata-btn-style\b")
RE_CHIP_BANNER_MISUSE = re.compile(r"\.(?:offline-banner|bridge-banner|standalone-banner)[^{]*\{[^}]*var\(--(?:usaf-)?chip\b", re.I | re.S)
RE_REDUCED_MOTION = re.compile(r"prefers-reduced-motion\s*:\s*reduce", re.I)
RE_SKIP_LINK = re.compile(r'<a\b[^>]*href\s*=\s*["\']#mainContent["\']', re.I)
RE_TOP_BAND_EL = re.compile(r'class\s*=\s*["\'][^"\']*\bapp-top-band\b', re.I)
RE_PASTE_LINK = re.compile(r"\bpaste/([A-Za-z0-9._-]+\.txt)\b")

ACTION_BAR_CLASSES = frozenset({
    "btn-row", "row", "action-bar", "actions", "card-actions", "modal-foot",
    "modal-footer", "toolbar-actions", "hero-actions", "step-actions",
    "band-actions", "app-actions",
})
OUTER_PRIMARY_SCOPES = frozenset({"card", "panel", "modal", "modal-box"})
BAR_PRIMARY_SCOPES = ACTION_BAR_CLASSES
PRIMARY_BTN_CLASSES = frozenset({"btn-primary", "btn-pri"})
CONTAINER_TAGS = frozenset({"div", "section", "footer", "header", "nav", "article", "form", "aside"})
MAX_BAR_BUTTONS = 4
MAX_PRIMARY_PER_SCOPE = 1


class _AppHtmlAuditor(HTMLParser):
    """Parse static HTML structure to inspect buttons, action bars, native disabled, and primary CTA counts."""

    # Initialize parser state and empty finding accumulator for rel_path.
    def __init__(self, rel_path: str) -> None:
        super().__init__(convert_charrefs=True)
        self.rel_path = rel_path
        self.findings: list[str] = []
        self._depth = 0
        self._stack: list[tuple[int, str, set[str], int, list[int], list[int]]] = []
        self._in_btn = False
        self._btn_line = 0
        self._btn_text: list[str] = []
        self._in_ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Track open containers, button start, and native disabled attributes.

        Args:
            tag: lower- or mixed-case HTML element tag name.
            attrs: list of (attribute_name, value) pairs on the tag.

        Returns:
            None.
        """
        t = tag.lower()
        if t in {"script", "style", "template"}:
            self._in_ignored += 1
            return
        if self._in_ignored:
            return
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())
        line = self.getpos()[0]
        if t == "button":
            if "disabled" in attr_map:
                self.findings.append(
                    f"{self.rel_path}:{line}: UI-11 native disabled attribute on <button> (use aria-disabled='true', DEC 24)"
                )
            self._in_btn = True
            self._btn_line = line
            self._btn_text = []
            self._record_button(classes, line)
            return
        if t in CONTAINER_TAGS:
            self._depth += 1
            is_bar = bool(classes & ACTION_BAR_CLASSES)
            is_scope = bool(classes & (OUTER_PRIMARY_SCOPES | BAR_PRIMARY_SCOPES))
            if is_bar or is_scope:
                self._stack.append((self._depth, t, classes, line, [], []))

    def handle_endtag(self, tag: str) -> None:
        """Close tracked containers and buttons, emitting UI-7 cap violations on exit.

        Args:
            tag: closing HTML element tag name.

        Returns:
            None.
        """
        t = tag.lower()
        if t in {"script", "style", "template"}:
            self._in_ignored = max(0, self._in_ignored - 1)
            return
        if self._in_ignored:
            return
        if t == "button" and self._in_btn:
            self._finish_button()
            self._in_btn = False
            return
        if t in CONTAINER_TAGS:
            if self._stack and self._stack[-1][0] == self._depth and self._stack[-1][1] == t:
                _, _, classes, line, bar_btns, pri_btns = self._stack.pop()
                if (classes & ACTION_BAR_CLASSES) and len(bar_btns) > MAX_BAR_BUTTONS:
                    self.findings.append(
                        f"{self.rel_path}:{line}: UI-7 action bar has {len(bar_btns)} buttons (max {MAX_BAR_BUTTONS})"
                    )
                if (classes & (OUTER_PRIMARY_SCOPES | BAR_PRIMARY_SCOPES)) and len(pri_btns) > MAX_PRIMARY_PER_SCOPE:
                    self.findings.append(
                        f"{self.rel_path}:{line}: UI-7 container has {len(pri_btns)} primary blue buttons "
                        f"(max {MAX_PRIMARY_PER_SCOPE})"
                    )
            self._depth = max(0, self._depth - 1)

    # Accumulate plain visible label text inside an open <button>.
    def handle_data(self, data: str) -> None:
        if self._in_btn and not self._in_ignored:
            self._btn_text.append(data)

    def _record_button(self, classes: set[str], line: int) -> None:
        """Attach button and primary CTA counts to nearest enclosing bar and container scopes.

        Args:
            classes: CSS class set on the current <button> element.
            line: source line number for error reporting.

        Returns:
            None.
        """
        is_primary = bool(classes & PRIMARY_BTN_CLASSES)
        for _, _, sc_classes, _, bar_btns, _ in reversed(self._stack):
            if sc_classes & ACTION_BAR_CLASSES:
                bar_btns.append(line)
                break
        if is_primary:
            hit_bar = False
            hit_outer = False
            for _, _, sc_classes, _, _, pri_btns in reversed(self._stack):
                is_bar = bool(sc_classes & BAR_PRIMARY_SCOPES)
                is_outer = bool(sc_classes & OUTER_PRIMARY_SCOPES)
                added = False
                if is_bar and not hit_bar:
                    pri_btns.append(line)
                    hit_bar = True
                    added = True
                if is_outer and not hit_outer:
                    if not added:
                        pri_btns.append(line)
                    hit_outer = True
                if hit_bar and hit_outer:
                    break

    # Validate accumulated button label text on closing </button>.
    def _finish_button(self) -> None:
        label = " ".join("".join(self._btn_text).split())
        if not label:
            return
        _check_button_label(self.rel_path, self._btn_line, label, self.findings)


def _check_button_label(rel_path: str, line: int, label: str, findings: list[str]) -> None:
    """Append UI-1/UI-2/UI-3 findings for one button label.

    Args:
        rel_path: repository-relative file path.
        line: source line number of the button.
        label: normalized text label inside the button.
        findings: mutable list to append finding strings into.

    Returns:
        None.
    """
    if RE_BAD_CLOSE_LABEL.match(label):
        findings.append(
            f"{rel_path}:{line}: UI-3 forbidden close label '{label}' (use 40x40 icon-only X)"
        )
    if RE_EMOJI_IN_BTN.search(label):
        findings.append(
            f"{rel_path}:{line}: UI-1 raw emoji or X character in button text '{label[:40]}' (use SVG)"
        )
    if RE_SHORTCUT_IN_BTN.search(label):
        findings.append(
            f"{rel_path}:{line}: UI-2 keyboard shortcut suffix in button text '{label[:40]}'"
        )


def _scan_script_blocks(rel_path: str, text: str) -> list[str]:
    """Scan inline <script> blocks for dynamic buttons, native .disabled, and XSS onclick sinks.

    Args:
        rel_path: repository-relative file path.
        text: full HTML document text.

    Returns:
        List of UI-2, UI-11, and UI-12 finding strings.
    """
    findings: list[str] = []
    for m in RE_SCRIPT_BLOCK.finditer(text):
        script_start_line = text[:m.start()].count("\n") + 1
        body = m.group(1)
        for bm in RE_JS_BUTTON.finditer(body):
            line = script_start_line + body[:bm.start()].count("\n")
            if re.search(r"\bdisabled\b", bm.group(1), re.I):
                findings.append(
                    f"{rel_path}:{line}: UI-11 native disabled attribute in JS button (use aria-disabled='true', DEC 24)"
                )
            raw_lbl = RE_TAG.sub(" ", bm.group(2))
            cleaned = re.sub(r"\$\{[^}]*\}", " ", raw_lbl)
            label = " ".join(cleaned.split())
            if label:
                _check_button_label(rel_path, line, label, findings)
        for dm in RE_JS_DISABLED_ASSIGN.finditer(body):
            line = script_start_line + body[:dm.start()].count("\n")
            findings.append(
                f"{rel_path}:{line}: UI-11 native .disabled assignment in JS (use aria-disabled, DEC 24)"
            )
        for xm in RE_ON_ATTR_XSS.finditer(body):
            line = script_start_line + body[:xm.start()].count("\n")
            findings.append(
                f"{rel_path}:{line}: UI-12 inline on* attribute with ${'{esc(...)}'} XSS risk (use data-* delegation)"
            )
    return findings


def scan_html(rel_path: str, text: str) -> list[str]:
    """Audit one HTML app file against UI-1 through UI-14 and return finding strings.

    Args:
        rel_path: repository-relative POSIX path to the HTML file.
        text: full UTF-8 content of the HTML file.

    Returns:
        List of finding strings (empty when compliant).
    """
    auditor = _AppHtmlAuditor(rel_path)
    auditor.feed(text)
    findings = list(auditor.findings)
    findings.extend(_scan_script_blocks(rel_path, text))
    no_comments = RE_CSS_COMMENT.sub("", RE_HTML_COMMENT.sub("", text))
    if RE_OFFLINE_MODE.search(no_comments):
        findings.append(
            f"{rel_path}:1: UI-4 forbidden 'Offline mode' text (use standard desktop-shortcut standalone banner, DEC 20)"
        )
    if "ico-sun" in no_comments and "ico-moon" in no_comments:
        if RE_RAIL_SVG_BLOCK.search(no_comments) and not RE_SCOPED_SUN_HIDE.search(no_comments):
            findings.append(
                f"{rel_path}:1: UI-5 .rail-icon-btn svg display:block overrides .ico-sun display:none "
                "(add .rail-icon-btn .ico-sun { display: none; })"
            )
    if RE_FIXED_CLOSE.search(no_comments) or not RE_TOP_BAND_EL.search(no_comments):
        findings.append(
            f"{rel_path}:1: UI-6 Option C .app-top-band required with zero floating position:fixed close buttons"
        )
    if not RE_TUTORIAL_REF.search(no_comments):
        findings.append(f"{rel_path}:1: UI-8 missing first-run tutorial modal/trigger")
    elif not RE_TUTORIAL_LOGO_128.search(no_comments):
        findings.append(f"{rel_path}:1: UI-8 tutorial intro logo must be full-size 128px")
    if RE_ON_ATTR_XSS.search(no_comments):
        findings.append(
            f"{rel_path}:1: UI-12 inline on* attribute interpolation (use data-* delegated listeners)"
        )
    if not RE_REDUCED_MOTION.search(no_comments):
        findings.append(f"{rel_path}:1: UI-13 missing @media (prefers-reduced-motion: reduce) support")
    if not RE_SKIP_LINK.search(no_comments):
        findings.append(f"{rel_path}:1: UI-13 missing skip-to-main link (#mainContent)")
    if RE_CHIP_BANNER_MISUSE.search(no_comments):
        findings.append(f"{rel_path}:1: UI-13 standalone banner must not use reserved --chip yellow")
    if RE_DATA_BTN_STYLE_DRIFT.search(no_comments):
        findings.append(f"{rel_path}:1: UI-14 use canonical data-button-style attribute (not data-btn-style)")
    return findings


def _collect_manifest_apps(data: dict) -> list[tuple[dict, dict[str, dict]]]:
    """Collect (app_dict, step_lookup) pairs across all bundles in paste_bundles.json.

    Args:
        data: parsed paste_bundles.json dictionary.

    Returns:
        List of (app_entry_dict, step_name_to_dict) tuples.
    """
    bundles = data.get("bundles") if isinstance(data.get("bundles"), list) else [data]
    pairs: list[tuple[dict, dict[str, dict]]] = []
    for bundle in bundles:
        if not isinstance(bundle, dict):
            continue
        steps_list = bundle.get("steps") or []
        step_map = {
            str(s.get("name")): s
            for s in (steps_list if isinstance(steps_list, list) else [])
            if isinstance(s, dict) and s.get("name")
        }
        apps_list = bundle.get("apps") or []
        for app in (apps_list if isinstance(apps_list, list) else []):
            if isinstance(app, dict):
                pairs.append((app, step_map))
    return pairs


def _check_e2e_defaults(rel_path: str, app: dict, step_map: dict[str, dict]) -> list[str]:
    """Return UI-10 findings for core SharePoint/flow steps disabled by default in an E2E round.

    Args:
        rel_path: repository-relative manifest path.
        app: single app configuration entry from bundle['apps'].
        step_map: step name to step definition mapping.

    Returns:
        List of UI-10 finding strings.
    """
    if str(app.get("mode", "")).lower() != "test":
        return []
    app_name = str(app.get("name", ""))
    if "e2e" not in app_name.lower():
        return []
    out: list[str] = []
    steps_raw = app.get("steps") or []
    for entry in (steps_raw if isinstance(steps_raw, list) else []):
        step = step_map.get(entry) if isinstance(entry, str) else entry
        if not isinstance(step, dict):
            continue
        label = str(step.get("label") or step.get("name") or "")
        combined = f"{step.get('label') or ''} {step.get('name') or ''}"
        if step.get("default") is False and RE_CORE_E2E_STEP.search(combined):
            out.append(f"{rel_path}:1: UI-10 E2E round '{app_name}' sets core step '{label}' to default=false")
    return out


def scan_manifest(rel_path: str, data: object, has_html_app: bool) -> list[str]:
    """Audit scripts/paste_bundles.json against UI-9 and UI-10.

    Args:
        rel_path: repository-relative path to paste_bundles.json.
        data: parsed JSON manifest object.
        has_html_app: True when the repo ships an app/*.html desktop WebUI.

    Returns:
        List of finding strings (empty when compliant).
    """
    if not isinstance(data, dict):
        return [f"{rel_path}:1: UI-9 manifest root must be a JSON object"]
    all_apps = _collect_manifest_apps(data)
    findings: list[str] = []
    if has_html_app:
        deploy_apps = [app for app, _ in all_apps if str(app.get("mode", "")).lower() == "deploy"]
        if not deploy_apps:
            findings.append(f"{rel_path}:1: UI-9 missing mode='deploy' app entry in paste_bundles.json")
        for app in deploy_apps:
            name = app.get("name", "<unnamed>")
            if not app.get("start"):
                findings.append(f"{rel_path}:1: UI-9 deploy app '{name}' is missing a 'start' script")
            if not app.get("uninstall"):
                findings.append(f"{rel_path}:1: UI-9 deploy app '{name}' is missing an 'uninstall' script")
    for app, step_map in all_apps:
        findings.extend(_check_e2e_defaults(rel_path, app, step_map))
    return findings


def _check_round_links(root: pathlib.Path, data: object) -> list[str]:
    """Verify README.md and go.md match declared paste/<slug>.txt bundles without stale paste links.

    Args:
        root: repository root Path.
        data: parsed scripts/paste_bundles.json object.

    Returns:
        List of UI-15 finding strings.
    """
    if not isinstance(data, dict):
        return []
    bundles = data.get("bundles") if isinstance(data.get("bundles"), list) else [data]
    declared = {
        str(b.get("out", "")).replace("\\", "/")
        for b in bundles
        if isinstance(b, dict) and RE_PASTE_LINK.fullmatch(str(b.get("out", "")).replace("\\", "/"))
    }
    if not declared:
        return []
    findings: list[str] = []
    seen_anywhere: set[str] = set()
    existing = [p for p in (root / "README.md", root / "go.md") if p.is_file()]
    for doc_path in existing:
        found = {f"paste/{m}" for m in RE_PASTE_LINK.findall(doc_path.read_text(encoding="utf-8", errors="replace"))}
        seen_anywhere |= found
        for stale in sorted(found - declared):
            findings.append(f"{doc_path.name}:1: UI-15 stale paste link '{stale}' not in scripts/paste_bundles.json")
        if len(declared) == 1:
            for missing in sorted(declared - found):
                findings.append(f"{doc_path.name}:1: UI-15 missing link to declared bundle '{missing}'")
    if existing and len(declared) > 1:
        for missing in sorted(declared - seen_anywhere):
            findings.append(f"scripts/paste_bundles.json:1: UI-15 declared bundle '{missing}' not linked in README.md or go.md")
    return findings


def scan_repo(root: pathlib.Path) -> tuple[list[str], int, int]:
    """Scan all HTML apps and paste_bundles.json under root.

    Args:
        root: repository root Path.

    Returns:
        Tuple of (findings, html_count, manifest_count).
    """
    findings: list[str] = []
    html_files: list[pathlib.Path] = []
    for pattern in HTML_GLOBS:
        html_files.extend(sorted(root.glob(pattern)))
    seen: set[pathlib.Path] = set()
    unique_html = [p for p in html_files if p.is_file() and not (p in seen or seen.add(p))]
    for path in unique_html:
        rel = path.relative_to(root).as_posix()
        findings.extend(scan_html(rel, path.read_text(encoding="utf-8", errors="replace")))

    manifest_count = 0
    manifest_path = root / "scripts/paste_bundles.json"
    if manifest_path.is_file():
        manifest_count = 1
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as err:
            findings.append(f"scripts/paste_bundles.json:1: UI-9 invalid JSON: {err}")
        else:
            has_app_html = any(p.relative_to(root).as_posix().startswith("app/") for p in unique_html)
            findings.extend(scan_manifest("scripts/paste_bundles.json", data, has_app_html))
            findings.extend(_check_round_links(root, data))
    return findings, len(unique_html), manifest_count


def _sample_clean_html() -> str:
    """Return a minimal compliant HTML app fixture for self-testing.

    Returns:
        Compliant minimal HTML document string passing UI-1..UI-14.
    """
    return """<!DOCTYPE html>
<html lang="en" data-button-style="default"><head><style>
.rail-icon-btn svg { display: block; }
.rail-icon-btn .ico-sun { display: none; }
.tut-logo { width: 128px; height: 128px; }
@media (prefers-reduced-motion: reduce) { * { transition: none; } }
</style></head><body>
<a class="skip-link" href="#mainContent">Skip to main content</a>
<header class="app-top-band">
  <span>Demo - Sample App - v1.0.0</span>
  <button class="btn btn-danger" aria-label="Close"><svg></svg></button>
</header>
<aside>
  <button class="rail-icon-btn"><svg class="ico-sun"></svg><svg class="ico-moon"></svg></button>
</aside>
<main id="mainContent">
  <section class="card">
    <div class="btn-row">
      <button class="btn">Back</button>
      <button class="btn">Refresh</button>
      <button class="btn">Copy</button>
      <button class="btn btn-primary">Run</button>
    </div>
  </section>
  <div id="tutorialModal"><img class="tut-logo" width="128" height="128" alt="Demo"></div>
</main>
</body></html>
"""


def _extra_edge_checks(clean: str) -> list[tuple[str, bool]]:
    """Return regression checks for container nesting, multi-bar primary CTAs, UI-1/4/5/6/8/9 edges.

    Args:
        clean: valid baseline HTML fixture string.

    Returns:
        List of (label, passed) boolean tuples.
    """
    nested_two_pri = clean.replace(
        '<div class="btn-row">',
        '<div class="card-header"><span>Hdr</span></div><div class="btn-row">',
    ).replace('<button class="btn">Copy</button>', '<button class="btn btn-primary">Save</button>')
    two_bars_two_pri = clean.replace(
        "</section>",
        '<div class="btn-row"><button class="btn btn-primary">Second</button></div></section>',
    )
    fixed_with_band = clean.replace("</style>", ".end-session-btn { position: fixed; right: 16px; }\n</style>")
    comment_offline = clean.replace("<body>", "<body><!-- DEC 20: never say Offline mode -->")
    bad_times = clean.replace("Copy", "× Copy")
    bad_tech = clean.replace("Copy", "⏭ Skip")
    alt_sun_css = clean.replace(
        ".rail-icon-btn .ico-sun { display: none; }",
        ".rail-icon-btn svg.ico-sun, [data-theme='dark'] .rail-icon-btn .ico-moon { display: none; }",
    )
    tour_logo = clean.replace("tutorialModal", "tourModal").replace(
        '.tut-logo { width: 128px; height: 128px; }', ""
    ).replace(
        '<img class="tut-logo" width="128" height="128" alt="Demo">',
        '<img width="128" height="128" class="tour-logo" alt="Demo">',
    )
    null_manifest = {"bundles": [{"steps": None, "apps": None}]}
    ok_dim_times = clean.replace("Copy", "Icons (40×40px)")
    return [
        ("UI-7 survives nested <div> inside .card", any("UI-7" in f for f in scan_html("app/d.html", nested_two_pri))),
        ("UI-7 catches 2 primary CTAs across 2 bars in 1 card", any("UI-7" in f for f in scan_html("app/d.html", two_bars_two_pri))),
        ("UI-6 catches fixed .end-session-btn even with top band", any("UI-6" in f for f in scan_html("app/d.html", fixed_with_band))),
        ("UI-4 ignores Offline mode in HTML comment", scan_html("app/d.html", comment_offline) == []),
        ("UI-1 catches multiplication sign × in button", any("UI-1" in f for f in scan_html("app/d.html", bad_times))),
        ("UI-1 allows dimension text 40×40px in button", scan_html("app/d.html", ok_dim_times) == []),
        ("UI-1 catches technical symbol ⏭ in button", any("UI-1" in f for f in scan_html("app/d.html", bad_tech))),
        ("UI-5 allows svg.ico-sun comma-grouped hide rule", scan_html("app/d.html", alt_sun_css) == []),
        ("UI-8 allows tourModal with width-before-class img", scan_html("app/d.html", tour_logo) == []),
        ("UI-9 catches empty/null manifest when HTML app exists", any("UI-9" in f for f in scan_manifest("scripts/paste_bundles.json", null_manifest, True))),
    ] + _ui11_to_14_checks(clean)


def _ui11_to_14_checks(clean: str) -> list[tuple[str, bool]]:
    """Return regression checks for UI-11..UI-14, Round 2 JS/label audit, and non-dict manifest root.

    Args:
        clean: valid baseline HTML fixture string.

    Returns:
        List of (label, passed) boolean tuples.
    """
    bad_html_dis = clean.replace('<button class="btn">Back</button>', '<button class="btn" disabled>Back</button>')
    bad_js_dis = clean.replace("</body>", "<script>var h='<button class=\"btn\" disabled>X</button>';</script></body>")
    bad_js_prop = clean.replace("</body>", "<script>btn.disabled = true;</script></body>")
    bad_js_esc = clean.replace("</body>", "<script>var h='<button>Go (Esc)</button>';</script></body>")
    bad_xss = clean.replace("</body>", "<script>var h=`<div onclick=\"run('${esc(x)}')\"></div>`;</script></body>")
    bad_motion = clean.replace("@media (prefers-reduced-motion: reduce) { * { transition: none; } }", "")
    bad_skip = clean.replace('href="#mainContent"', 'href="#other"').replace('id="mainContent"', 'id="other"')
    bad_chip = clean.replace("</style>", ".standalone-banner { background: var(--chip); }\n</style>")
    bad_btn_style = clean.replace('data-button-style="default"', 'data-btn-style="default"')
    label_e2e = {
        "bundles": [{
            "steps": [{"name": "seed", "label": "Prepare SharePoint flows", "default": False}],
            "apps": [{"name": "Demo E2E", "mode": "test", "steps": ["seed"]}],
        }]
    }
    return [
        ("UI-11 catches native disabled attribute on HTML button", any("UI-11" in f for f in scan_html("app/d.html", bad_html_dis))),
        ("UI-11 catches native disabled attribute on JS button", any("UI-11" in f for f in scan_html("app/d.html", bad_js_dis))),
        ("UI-11 catches JS .disabled property assignment", any("UI-11" in f for f in scan_html("app/d.html", bad_js_prop))),
        ("UI-2 catches (Esc) inside dynamic JS button", any("UI-2" in f for f in scan_html("app/d.html", bad_js_esc))),
        ("UI-12 catches inline onclick esc() XSS interpolation", any("UI-12" in f for f in scan_html("app/d.html", bad_xss))),
        ("UI-13 catches missing prefers-reduced-motion", any("UI-13" in f for f in scan_html("app/d.html", bad_motion))),
        ("UI-13 catches missing #mainContent skip link", any("UI-13" in f for f in scan_html("app/d.html", bad_skip))),
        ("UI-13 catches --chip yellow on standalone banner", any("UI-13" in f for f in scan_html("app/d.html", bad_chip))),
        ("UI-14 catches data-btn-style attribute drift", any("UI-14" in f for f in scan_html("app/d.html", bad_btn_style))),
        ("UI-9 catches non-dict JSON root in manifest", any("UI-9" in f for f in scan_manifest("scripts/paste_bundles.json", ["bad"], True))),
        ("UI-10 catches E2E default=false via step label", any("UI-10" in f for f in scan_manifest("scripts/paste_bundles.json", label_e2e, False))),
    ] + _ui15_checks(clean)


def _ui15_checks(clean: str) -> list[tuple[str, bool]]:
    """Return UI-15 unit tests verifying README.md/go.md paste bundle links against paste_bundles.json.

    Args:
        clean: valid baseline HTML string for synthetic repository checks.

    Returns:
        List of (label, passed) boolean test pairs.
    """
    m = {"bundles": [{"out": "paste/demo.txt", "apps": [{"name": "Demo", "mode": "deploy", "start": "S.ps1", "uninstall": "U.ps1"}]}]}
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app").mkdir()
        (r / "scripts").mkdir()
        (r / "app/demo.html").write_text(clean, encoding="utf-8")
        (r / "scripts/paste_bundles.json").write_text(json.dumps(m), encoding="utf-8")
        (r / "README.md").write_text("Open paste/demo.txt to run.\n", encoding="utf-8")
        (r / "go.md").write_text("Step 1: paste/demo.txt\n", encoding="utf-8")
        ok_findings, _, _ = scan_repo(r)
        (r / "README.md").write_text("Open paste/Demo-old.txt instead.\n", encoding="utf-8")
        stale_findings, _, _ = scan_repo(r)
        (r / "go.md").write_text("Step 1: follow instructions.\n", encoding="utf-8")
        miss_findings, _, _ = scan_repo(r)
    return [
        ("UI-15 passes when README.md and go.md match declared paste/<slug>.txt", ok_findings == []),
        ("UI-15 catches stale paste/*.txt link in README.md", any("UI-15" in f and "README.md" in f for f in stale_findings)),
        ("UI-15 catches missing declared bundle link in go.md", any("UI-15" in f and "go.md" in f for f in miss_findings)),
    ]


def _manifest_and_repo_checks(clean: str) -> list[tuple[str, bool]]:
    """Run UI-9/UI-10 manifest and synthetic repo scan checks.

    Args:
        clean: valid Option C HTML sample string for synthetic repo check.

    Returns:
        List of (label, passed) check pairs.
    """
    good_manifest = {
        "bundles": [{
            "out": "paste/demo.ps1",
            "steps": [{"name": "Prepare Demo flows", "default": True}],
            "apps": [
                {"name": "Demo", "mode": "deploy", "start": "Start.ps1", "uninstall": "Uninstall.ps1"},
                {"name": "Demo E2E", "mode": "test", "steps": ["Prepare Demo flows"]},
            ],
        }]
    }
    bad_nodeploy = {"bundles": [{"apps": [{"name": "Demo E2E", "mode": "test", "steps": []}]}]}
    bad_nostart = {"bundles": [{"apps": [{"name": "Demo", "mode": "deploy", "start": None, "uninstall": "U.ps1"}]}]}
    bad_e2e = {
        "bundles": [{
            "steps": [{"name": "Set up the Audit Site", "default": False}],
            "apps": [
                {"name": "Demo", "mode": "deploy", "start": "S.ps1", "uninstall": "U.ps1"},
                {"name": "Demo E2E", "mode": "test", "steps": ["Set up the Audit Site"]},
            ],
        }]
    }
    checks = [
        ("clean manifest passes", scan_manifest("scripts/paste_bundles.json", good_manifest, True) == []),
        ("UI-9 catches missing deploy app", any("UI-9" in f for f in scan_manifest("scripts/paste_bundles.json", bad_nodeploy, True))),
        ("UI-9 catches deploy missing start", any("UI-9" in f for f in scan_manifest("scripts/paste_bundles.json", bad_nostart, True))),
        ("UI-10 catches E2E core step default=false", any("UI-10" in f for f in scan_manifest("scripts/paste_bundles.json", bad_e2e, True))),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "app").mkdir()
        (root / "scripts").mkdir()
        (root / "app/demo.html").write_text(clean, encoding="utf-8")
        (root / "scripts/paste_bundles.json").write_text(json.dumps(good_manifest), encoding="utf-8")
        found, h_cnt, m_cnt = scan_repo(root)
        checks.append(("scan_repo clean synthetic repo passes", found == [] and h_cnt == 1 and m_cnt == 1))
    return checks


def _build_self_test_checks() -> list[tuple[str, bool]]:
    """Run seeded positive and negative test cases and return (label, passed) pairs.

    Returns:
        List of (label, passed) tuples for UI-1..UI-15 and synthetic repo checks.
    """
    clean = _sample_clean_html()
    bad_emoji = clean.replace("Refresh", "🔄 Refresh")
    bad_shortcut = clean.replace("Back", "Back (Esc)")
    bad_close = clean.replace('aria-label="Close"><svg></svg>', ">✕ Close")
    bad_offline = clean.replace("Sample App", "Offline mode")
    bad_sun = clean.replace(".rail-icon-btn .ico-sun { display: none; }", ".ico-sun { display: none; }")
    bad_fixed = clean.replace('class="app-top-band"', 'class="legacy"').replace(
        "</style>", ".close-btn { position: fixed; top: 12px; }\n</style>"
    )
    bad_five_btns = clean.replace(
        '<button class="btn btn-primary">Run</button>',
        '<button class="btn">Extra</button><button class="btn btn-primary">Run</button>',
    )
    bad_two_pri = clean.replace('<button class="btn">Copy</button>', '<button class="btn btn-primary">Save</button>')
    bad_no_tut = clean.replace("tutorialModal", "infoBox")
    bad_small_logo = clean.replace("128px", "72px").replace('width="128"', 'width="72"')
    bad_dis_expr = clean.replace("</body>", "<script>btn.disabled = !ready;</script></body>")
    bad_modal_box = clean.replace(
        "</body>",
        '<div class="modal-box"><div class="modal-scroll-body"><button class="btn btn-primary">A</button></div>'
        '<div class="modal-footer"><button class="btn btn-primary">B</button></div></div></body>',
    )
    return [
        ("clean HTML passes", scan_html("app/demo.html", clean) == []),
        ("UI-1 catches emoji in button", any("UI-1" in f for f in scan_html("app/demo.html", bad_emoji))),
        ("UI-2 catches (Esc) in button", any("UI-2" in f for f in scan_html("app/demo.html", bad_shortcut))),
        ("UI-3 catches '✕ Close' label", any("UI-3" in f for f in scan_html("app/demo.html", bad_close))),
        ("UI-4 catches 'Offline mode'", any("UI-4" in f for f in scan_html("app/demo.html", bad_offline))),
        ("UI-5 catches Sun/Moon specificity bug", any("UI-5" in f for f in scan_html("app/demo.html", bad_sun))),
        ("UI-6 catches floating fixed close", any("UI-6" in f for f in scan_html("app/demo.html", bad_fixed))),
        ("UI-7 catches >4 buttons in action bar", any("UI-7" in f for f in scan_html("app/demo.html", bad_five_btns))),
        ("UI-7 catches >1 primary blue button", any("UI-7" in f for f in scan_html("app/demo.html", bad_two_pri))),
        ("UI-7 catches 2 primary CTAs across modal-box sections", any("UI-7" in f for f in scan_html("app/demo.html", bad_modal_box))),
        ("UI-8 catches missing tutorial", any("UI-8" in f for f in scan_html("app/demo.html", bad_no_tut))),
        ("UI-8 catches <128px tutorial logo", any("UI-8" in f for f in scan_html("app/demo.html", bad_small_logo))),
        ("UI-11 catches negated .disabled assignment", any("UI-11" in f for f in scan_html("app/demo.html", bad_dis_expr))),
    ] + _manifest_and_repo_checks(clean) + _extra_edge_checks(clean)


def self_test() -> int:
    """Run unit tests for check_app_ui.py and return 0 on pass, 1 on fail."""
    checks = _build_self_test_checks()
    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("ok   " if ok else "FAIL ") + label)
    print("APP UI TEST PASS" if not failed else f"APP UI TEST FAIL: {', '.join(failed)}")
    return 0 if not failed else 1


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run either self-test or repo audit.

    Args:
        argv: optional argument list overriding sys.argv[1:].

    Returns:
        Exit code 0 on pass, 1 on any UI or manifest violation.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--test", action="store_true", help="run self-test")
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=ROOT, help="repository root to scan")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    findings, h_cnt, m_cnt = scan_repo(args.root.resolve())
    for line in findings:
        print(line)
    if findings:
        print(f"APP UI FAIL: {len(findings)} finding(s) across {h_cnt} HTML file(s), {m_cnt} manifest(s)")
        return 1
    print(f"APP UI PASS: {h_cnt} HTML file(s), {m_cnt} manifest(s) checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
