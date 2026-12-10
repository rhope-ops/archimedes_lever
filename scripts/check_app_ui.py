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
    UI-7. Anti-sprawl caps: max 4 buttons per action bar; max 1 primary blue button per card/modal footer/action bar
          (always on; UI-23 below adds the count per screen for apps on the layout system).
    UI-8. First-run tutorial present with a full-size 128px app logo.
    UI-11. Zero native disabled attributes / .disabled = assignments (use aria-disabled='true', DEC 24).
    UI-12. Zero inline on* attributes interpolating ${esc(...)} XSS vectors (use data-* delegation).
    UI-13. Reduced motion (@media (prefers-reduced-motion: reduce)), #mainContent skip link, no --chip standalone banner.
    UI-14. Canonical data-button-style root attribute (never data-btn-style).
    UI-17. No base64 data-URI payload over 20 KB in app HTML (ship a file or an inline SVG, DEC 2026-12-08).
    UI-18. The top-band Update button (id topUpdateChip) has text only, no icon (docs/standards/app-ui-standard.md section 2).
    UI-19. A version in the "Update available (...)" text starts with "v" (v1.2.3, never 1.2.3 or a bare number).
    UI-20. The signed-in person's name (id shellWelcome) sits in the side rail (<aside>), not in the top band.
  Layout system (docs/standards/app-layout-rules.md, the Administrator, 2026-12-10). Opt-in: these rules FAIL only
  where .check has the line `ui-system: 2` (an app that is on the layout system); elsewhere they print WARN lines and
  the check passes, so a kit sync never turns an app that is not reworked yet (or a frozen app) red:
    UI-21. Font sizes in the app's own CSS are on the type scale 12/14/16/24/32 px (app/src/*.css; the shell is not counted).
    UI-22. No inline style= (or script .style.) with margin, padding or gap in the app's body and script templates.
    UI-23. At most 1 primary blue button per screen: a .view-section, a .modal-box, or a [data-screen] wizard step.
    UI-24. Every input, select and textarea has a visible label (label[for], aria-labelledby, or a .field label).
    UI-25. Every .chip has a tone class (chip-ok, chip-warn, chip-bad, chip-neutral, chip-info, chip-skip).
    UI-26. At most 4 buttons in a card (a segmented control, a menu, a table or row actions count as one tool).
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
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_app_html import UI_SYSTEM_ENFORCED, ui_system_level  # noqa: E402 - the one opt-in parser (.check ui-system)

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
RE_UPDATE_CHIP = re.compile(r'<button\b[^>]*\bid\s*=\s*["\']topUpdateChip["\'][^>]*>(.*?)</button>', re.I | re.S)
RE_UPDATE_TEXT_JS = re.compile(r"Update available \('\s*\+\s*(.{0,120})")
RE_UPDATE_TEXT_BARE = re.compile(r"Update available \((?=[\d.]+\))")
RE_WHO_EL = re.compile(r'\bid\s*=\s*["\']shellWelcome["\']', re.I)
RE_DATA_BTN_STYLE_DRIFT = re.compile(r"\bdata-btn-style\b")
RE_CHIP_BANNER_MISUSE = re.compile(r"\.(?:offline-banner|bridge-banner|standalone-banner)[^{]*\{[^}]*var\(--(?:usaf-)?chip\b", re.I | re.S)
RE_REDUCED_MOTION = re.compile(r"prefers-reduced-motion\s*:\s*reduce", re.I)
RE_SKIP_LINK = re.compile(r'<a\b[^>]*href\s*=\s*["\']#mainContent["\']', re.I)
RE_TOP_BAND_EL = re.compile(r'class\s*=\s*["\'][^"\']*\bapp-top-band\b', re.I)
RE_PASTE_LINK = re.compile(r"\bpaste/([A-Za-z0-9._-]+\.txt)\b", re.I)
RE_PASTE_DECL = re.compile(r"^(?:\./)*(?:scripts/gov/)?paste/([A-Za-z0-9._-]+\.(?:txt|ps1))$", re.I)
RE_BAD_BUNDLE_TITLE = re.compile(
    r"(?i)(?:\b(?:engine-v\d+|kit-v\d+|shell\s+v\d|rest\s+fix|pre-pilot|platform\s+check|computer\s+check|probe)\b"
    r"|\bauto-open\s+app/|\bround\s+[a-z]?\d+\b)"
)
RE_ADMIN_TITLE = re.compile(r"\bthe\s+administrator\b", re.I)
RE_BIG_DATA_URI = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]{20480,}")   # UI-17: a base64 payload over 20 KB in app HTML
RE_JS_LINE_COMMENT = re.compile(r"(?m)(^|[ \t;{}()>])//[^\n]*")
TEAMS_EXT_FORBIDDEN = (
    (re.compile(r"(?:https?://[^\s)>]*)?\b(?:github\.com|raw\.githubusercontent\.com)\b", re.I), "GitHub URL"),
    (re.compile(r"\b(?:go|README)\.md\b", re.I), "internal repository doc reference"),
    (re.compile(
        r"\b(?:docs/(?:SPEC|PRIVACY_GATE|MAINTAINER)(?:_[A-Z0-9_]+)?(?:\.md)?|"
        r"paste_bundles\.json|anax\.lock\.json)\b",
        re.I,
    ), "internal doc or manifest reference"),
    (re.compile(
        r"(?i:\bpaste/[A-Za-z0-9._-]+\.(?:txt|ps1)\b)"
        r"|(?!(?:Anax/bundles/[A-Z][A-Za-z0-9._-]*\.txt\b))(?i:\bAnax/bundles/[A-Za-z0-9._-]+\.(?:txt|ps1)\b)"
    ), "internal paste path or invalid bundle name"),
    (re.compile(r"\b(?:engine-v\d+|kit[-\s]+v\d+(?:\.\d+)*)\b", re.I), "internal engine/kit version tag"),
    (re.compile(r"\b(?:test\s+round|round\s+[a-z]?\d+|fake\s+data|synthetic\s+(?:test\s+)?data"
                r"|pre-pilot|phase\s*0|not\s+tested\s+yet)\b", re.I), "internal test-round or dev jargon"),
    (re.compile(r"\bexternal(?:[- ]end[- ]user)?[- ]safe\b", re.I), "internal meta-label"),
    (RE_ADMIN_TITLE, 'internal role title ("the Administrator")'),
    (re.compile(r"🔺"), "decorative triangle emoji"),
    (re.compile(
        r"<(?:table|tr|td|th|thead|tbody|tfoot)\b|"
        r"^\s*(?:\|(?:\s*:?-+:?\s*\|)+|\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?)\s*$",
        re.I | re.M,
    ), "raw HTML or Markdown pipe table"),
)
README_CLUTTER_FORBIDDEN = (
    (re.compile(r"🔺"), "decorative triangle emoji"),
    (re.compile(r"\b(?:pre-pilot|phase\s*0|fake\s+data|not\s+tested\s+yet)\b", re.I), "stale pre-pilot or fake-data chatter"),
    (re.compile(r"(?:focus\s+more\s+on\s+the\s+mission|keep\s+your\s+eyes\s+on)", re.I), "promotional fluff"),
    (RE_ADMIN_TITLE, 'internal role title ("the Administrator")'),
    (re.compile(r"\b(?:kit[-\s]+v\d+(?:\.\d+)*|kit\s+kit\b|PRIVACY_GATE|synthetic\s+(?:test\s+)?data)\b", re.I), "internal kit/test jargon"),
)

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
MAX_PRIMARY_PER_SCREEN = 1
MAX_CARD_BUTTONS = 4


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


def _strip_script_line_comments(text: str) -> str:
    """Strip single-line // JS comments inside script tags without disturbing https:// URLs.

    Args:
        text: HTML text already stripped of HTML and CSS block comments.

    Returns:
        Text with single-line // comments removed inside <script> blocks.
    """
    return RE_SCRIPT_BLOCK.sub(lambda m: RE_JS_LINE_COMMENT.sub(r"\1", m.group(0)), text)


def _top_bar_findings(rel_path: str, no_comments: str) -> list[str]:
    """Check the top band against docs/standards/app-ui-standard.md section 2 (UI-18, UI-19, UI-20).

    Args:
        rel_path: repository-relative POSIX path to the HTML file.
        no_comments: the HTML text without HTML and CSS comments.

    Returns:
        List of finding strings (empty when compliant).
    """
    out = []
    chip = RE_UPDATE_CHIP.search(no_comments)
    if chip and "<svg" in chip.group(1).lower():
        out.append(f"{rel_path}:1: UI-18 the Update button in the top band has no icon (text only)")
    bad_v = RE_UPDATE_TEXT_BARE.search(no_comments)
    for m in RE_UPDATE_TEXT_JS.finditer(no_comments):
        if "'v'" not in m.group(1) and '"v"' not in m.group(1):
            bad_v = m
    if bad_v:
        out.append(f'{rel_path}:1: UI-19 a version in "Update available (...)" starts with "v" (v1.2.3)')
    who = RE_WHO_EL.search(no_comments)
    if who:
        before = no_comments[:who.start()].lower()
        if before.rfind("<aside") <= before.rfind("</aside"):
            out.append(f"{rel_path}:1: UI-20 the signed-in person's name (shellWelcome) belongs in the side rail, not the top band")
    return out



# ---------------------------------------------------------------- layout system rules (UI-21..UI-26, 2026-12-10)
# docs/standards/app-layout-rules.md. UI-21 and UI-22 read the app's own source files (the build manifests' css, body
# and js parts), so the shared shell never counts against an app; a page with no manifest is its own source.
# UI-23..UI-26 read the static markup of the built page; scripts/check_app_layout.py measures what JS draws.
TYPE_SCALE_PX = frozenset({12, 14, 16, 24, 32})
LAYOUT_RULES = ("UI-21", "UI-22", "UI-23", "UI-24", "UI-25", "UI-26")
def is_layout_finding(line: str) -> bool:
    """Return True when a finding line belongs to one of the opt-in layout rules UI-21..UI-26."""
    return any(f": {rule} " in line for rule in LAYOUT_RULES)
VOID_TAGS = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"})
RE_FONT_SIZE = re.compile(r"\bfont-size\s*:\s*([0-9]*\.?[0-9]+)(px|rem)\b", re.I)
RE_FONT_SHORT = re.compile(r"\bfont\s*:[^;{}]*?(?<![\w.-])([0-9]*\.?[0-9]+)(px|rem)\b", re.I)
RE_STYLE_SPACING = re.compile(r"""\bstyle\s*=\s*\\?["'][^"'>]*?\b(margin|padding|gap)(?:-[a-z]+)?\s*:""", re.I)
RE_JS_STYLE_SPACING = re.compile(r"\.style\.(margin|padding|gap|rowGap|columnGap)\w*\s*=(?!=)")
RE_JS_CLASS_ATTR = re.compile(r"""class(?:Name)?\s*[=:]\s*\\?(["'`])((?:(?!\1).)*)\1""")
CHIP_TONES = frozenset({"chip-ok", "chip-warn", "chip-bad", "chip-neutral", "chip-info", "chip-skip"})
SCREEN_CLASSES = frozenset({"view-section", "modal-box"})
LABEL_TOOL_ROWS = frozenset({"toolbar", "list-toolbar", "list-pager"})
CARD_BUTTON_SKIP = frozenset({"seg", "menu-list", "action-list", "steps", "stats", "row-actions", "input-group"})
SKIP_TAGS = frozenset({"script", "style", "template"})
NO_LABEL_TYPES = frozenset({"hidden", "checkbox", "radio", "file", "submit", "button", "reset", "image"})


class _Node:
    """One element of the static page: tag, attributes, children, own text and source line."""

    __slots__ = ("tag", "attrs", "classes", "children", "parent", "text", "line")

    # Store the tag, attributes (lower-case names), class set and source line; children and text come later.
    def __init__(self, tag: str, attrs: dict[str, str], line: int, parent: "_Node | None") -> None:
        self.tag = tag
        self.attrs = attrs
        self.classes = set(attrs.get("class", "").split())
        self.children: list[_Node] = []
        self.parent = parent
        self.text: list[str] = []
        self.line = line

    def ancestors(self):
        """Yield the parent, then its parent, up to the root."""
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def walk(self):
        """Yield this node and every node under it, in document order."""
        yield self
        for child in self.children:
            yield from child.walk()

    def all_text(self) -> str:
        """Return the text of this node and every node under it, spaces collapsed."""
        return " ".join(" ".join(t for n in self.walk() for t in n.text).split())


class _TreeBuilder(HTMLParser):
    """Build a light element tree of a page; script, style and template content is left out."""

    # Start with an empty root node.
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("#root", {}, 1, None)
        self.cur = self.root
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Open an element (a void element closes at once); script, style and template blocks are skipped.

        Args:
            tag: the element name.
            attrs: (name, value) pairs.

        Returns:
            None.
        """
        t = tag.lower()
        if t in SKIP_TAGS:
            self._skip += 1
            return
        if self._skip:
            return
        node = _Node(t, {k.lower(): (v or "") for k, v in attrs}, self.getpos()[0], self.cur)
        self.cur.children.append(node)
        if t not in VOID_TAGS:
            self.cur = node

    def handle_endtag(self, tag: str) -> None:
        """Close the nearest open element with this name (tolerates unclosed children).

        Args:
            tag: the element name.

        Returns:
            None.
        """
        t = tag.lower()
        if t in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
            return
        node = self.cur
        while node is not self.root and node.tag != t:
            node = node.parent
        if node is not self.root:
            self.cur = node.parent

    # Keep text on the open element (button names, labels, chips).
    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self.cur.text.append(data)


def _build_tree(text: str) -> _Node:
    """Parse HTML text into a _Node tree and return its root."""
    builder = _TreeBuilder()
    builder.feed(text)
    builder.close()
    return builder.root


def _screen_of(node: _Node) -> _Node | None:
    """Return the screen state a node belongs to, else None (the page).

    The nearest .view-section, .modal-box, [data-screen] wizard step, or element that starts [hidden] (a form, step or
    result that opens later is a state of its own; scripts/check_app_layout.py counts what is visible at once).
    """
    for anc in [node, *node.ancestors()]:
        if anc.classes & SCREEN_CLASSES or "data-screen" in anc.attrs or "hidden" in anc.attrs:
            return anc
    return None


def _primary_findings(rel_path: str, root: _Node) -> list[str]:
    """UI-23: at most 1 primary blue button per screen (a view, a dialog, or a [data-screen] wizard step).

    Args:
        rel_path: repository-relative page path.
        root: the page tree.

    Returns:
        One finding line per screen with more than one primary button.
    """
    screens: dict[int, tuple[_Node | None, list[_Node]]] = {}
    for node in root.walk():
        if node.tag in {"button", "a"} and node.classes & PRIMARY_BTN_CLASSES:
            scr = _screen_of(node)
            screens.setdefault(id(scr), (scr, []))[1].append(node)
    out = []
    for scr, btns in screens.values():
        if len(btns) > MAX_PRIMARY_PER_SCREEN:
            where = (scr.attrs.get("id") or scr.tag) if scr is not None else "the page"
            line = scr.line if scr is not None else btns[1].line
            out.append(f"{rel_path}:{line}: UI-23 screen {where} has {len(btns)} primary blue buttons (max {MAX_PRIMARY_PER_SCREEN}; "
                       f"lines {', '.join(str(b.line) for b in btns)})")
    return out


def _has_visible_label(node: _Node, label_for: set[str], texts: dict[str, str]) -> bool:
    """Return True when a form control has a label a person can see (as the layout test decides it).

    Args:
        node: an input, select or textarea.
        label_for: ids named by a label[for] that has text.
        texts: element id to its text.

    Returns:
        True for label[for], a wrapping label, aria-labelledby to an element with text, a .field label, or aria-label
        on a control inside a table cell or a tool row (the column head or the row names it).
    """
    if node.attrs.get("id") in label_for:
        return True
    if any(a.tag == "label" and a.all_text() for a in node.ancestors()):
        return True
    if any(texts.get(i) for i in node.attrs.get("aria-labelledby", "").split()):
        return True
    for anc in node.ancestors():
        if "field" in anc.classes:
            if any((n.tag == "label" or "field-label" in n.classes) and n.all_text() for n in anc.walk()):
                return True
            break
    if node.attrs.get("aria-label"):
        return any(a.tag in {"td", "th"} or a.classes & LABEL_TOOL_ROWS for a in node.ancestors())
    return False


def _label_findings(rel_path: str, root: _Node) -> list[str]:
    """UI-24: every input, select and textarea has a visible label.

    Args:
        rel_path: repository-relative page path.
        root: the page tree.

    Returns:
        One finding line per control without a visible label.
    """
    label_for = {n.attrs.get("for", "") for n in root.walk() if n.tag == "label" and n.all_text()}
    texts = {n.attrs["id"]: n.all_text() for n in root.walk() if n.attrs.get("id")}
    out = []
    for node in root.walk():
        if node.tag not in {"input", "select", "textarea"}:
            continue
        if node.tag == "input" and node.attrs.get("type", "text").lower() in NO_LABEL_TYPES:
            continue
        if not _has_visible_label(node, label_for, texts):
            name = node.attrs.get("id") or node.attrs.get("name") or node.tag
            out.append(f"{rel_path}:{node.line}: UI-24 {node.tag} '{name}' has no visible label "
                       "(label[for], aria-labelledby to visible text, or a .field label; a placeholder is not a label)")
    return out


def _chip_findings(rel_path: str, root: _Node) -> list[str]:
    """UI-25: every .chip has a tone class (chip-ok, chip-warn, chip-bad, chip-neutral, chip-info or chip-skip).

    Args:
        rel_path: repository-relative page path.
        root: the page tree.

    Returns:
        One finding line per chip without a tone.
    """
    return [f"{rel_path}:{n.line}: UI-25 .chip '{n.all_text()[:30]}' has no tone class ({', '.join(sorted(CHIP_TONES))})"
            for n in root.walk() if "chip" in n.classes and not n.classes & CHIP_TONES]


def _card_button_findings(rel_path: str, root: _Node) -> list[str]:
    """UI-26: at most 4 buttons in a card at once.

    A segmented control, a menu, a table, an action list, a stats strip or row actions count as one tool. A part of the
    card that starts [hidden] (a form or a step that opens later) is a state of its own and is counted on its own.

    Args:
        rel_path: repository-relative page path.
        root: the page tree.

    Returns:
        One finding line per card state with more than 4 buttons.
    """
    out = []
    for card in root.walk():
        if "card" not in card.classes:
            continue
        states: dict[int, list[_Node]] = {}
        for node in card.walk():
            if node is card or not (node.tag == "button" or (node.tag == "a" and "btn" in node.classes)):
                continue
            path = []
            for anc in [node, *node.ancestors()]:
                if anc is card:
                    break
                path.append(anc)
            if any("card" in a.classes or a.classes & CARD_BUTTON_SKIP or a.tag in {"table", "details"} for a in path[1:]):
                continue
            state = next((a for a in path if "hidden" in a.attrs), card)
            states.setdefault(id(state), []).append(node)
        worst = max((len(b) for b in states.values()), default=0)
        if worst > MAX_CARD_BUTTONS:
            out.append(f"{rel_path}:{card.line}: UI-26 card has {worst} buttons at once (max {MAX_CARD_BUTTONS}; "
                       "move rare actions to a .menu or the side panel)")
    return out


def _js_chip_findings(rel_path: str, text: str) -> list[str]:
    """UI-25 in script text: a class string that holds the word chip and no tone, written out in full (no ${...} or + join).

    Args:
        rel_path: repository-relative path of the script or page.
        text: the script text.

    Returns:
        One finding line per such class string.
    """
    out = []
    for m in RE_JS_CLASS_ATTR.finditer(text):
        value = m.group(2)
        tokens = set(value.split())
        if "chip" not in tokens or tokens & CHIP_TONES or any(c in value for c in "'\"`+$"):
            continue  # a class built from parts (a tone added by + or ${...}) is checked in the browser, not here
        if text[m.end():m.end() + 3].lstrip().startswith("+"):
            continue
        out.append(f"{rel_path}:{text[:m.start()].count(chr(10)) + 1}: UI-25 class \"{value[:40]}\" has a chip with no tone class")
    return out


def scan_static_layout(rel_path: str, text: str) -> list[str]:
    """Run UI-23..UI-26 on the static markup of one page and UI-25 on its inline scripts.

    Args:
        rel_path: repository-relative POSIX path to the HTML file.
        text: full page text.

    Returns:
        List of finding strings (empty when compliant).
    """
    root = _build_tree(RE_HTML_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text))
    out = _primary_findings(rel_path, root) + _label_findings(rel_path, root)
    out += _chip_findings(rel_path, root) + _card_button_findings(rel_path, root)
    for m in RE_SCRIPT_BLOCK.finditer(text):
        start = text[:m.start()].count("\n")
        out += [_shift_line(f, start) for f in _js_chip_findings(rel_path, m.group(1))]
    return out


def _shift_line(finding: str, offset: int) -> str:
    """Add offset to the line number of a "path:line: ..." finding."""
    path, line, rest = finding.split(":", 2)
    return f"{path}:{int(line) + offset}:{rest}"


def scan_css_scale(rel_path: str, css: str) -> list[str]:
    """UI-21: every font size in app CSS is on the type scale 12/14/16/24/32 px (rem counts as 16 px).

    Args:
        rel_path: repository-relative path of the CSS (or of the page whose style it is).
        css: the CSS text.

    Returns:
        One finding line per size off the scale.
    """
    clean = RE_CSS_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), css)
    out = []
    for pat in (RE_FONT_SIZE, RE_FONT_SHORT):
        for m in pat.finditer(clean):
            px = float(m.group(1)) * (16 if m.group(2).lower() == "rem" else 1)
            if px not in TYPE_SCALE_PX:
                line = clean[:m.start()].count("\n") + 1
                out.append(f"{rel_path}:{line}: UI-21 font size {m.group(1)}{m.group(2)} is off the type scale "
                           "(12, 14, 16, 24 or 32 px)")
    return out


def scan_inline_spacing(rel_path: str, text: str) -> list[str]:
    """UI-22: no inline style with margin, padding or gap in app markup or script templates (use a spacing class).

    Args:
        rel_path: repository-relative path of the body HTML, script or page.
        text: its text.

    Returns:
        One finding line per inline spacing style.
    """
    out = []
    for pat, what in ((RE_STYLE_SPACING, "inline style="), (RE_JS_STYLE_SPACING, "script .style.")):
        for m in pat.finditer(text):
            line = text[:m.start()].count("\n") + 1
            out.append(f"{rel_path}:{line}: UI-22 {what} sets {m.group(1)} (use a spacing class on the 8/16/24 scale)")
    return out


def _manifest_parts(root: pathlib.Path) -> tuple[list[tuple[str, str, str]], set[pathlib.Path]]:
    """Return the app source parts named by the build manifests and the pages they build.

    Args:
        root: repository root Path.

    Returns:
        ([(kind "css"|"body"|"js", rel path, text)], {built page paths}).
    """
    parts: list[tuple[str, str, str]] = []
    built: set[pathlib.Path] = set()
    for pattern in ("app/src/*.manifest.json", "engine/admin/src/*.manifest.json"):
        for mpath in sorted(root.glob(pattern)):
            try:
                data = json.loads(mpath.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            slug = str(data.get("slug") or mpath.name.replace(".manifest.json", "")).strip()
            built.add((root / str(data.get("output") or f"app/{slug}.html").strip()).resolve())
            for kind, ext in (("css", "css"), ("body", "body.html"), ("js", "js")):
                name = data.get(kind) if isinstance(data.get(kind), str) and data.get(kind).strip() else f"{slug}.{ext}"
                src = (mpath.parent / name.strip()).resolve()
                if src.is_file():
                    parts.append((kind, src.relative_to(root.resolve()).as_posix(), src.read_text(encoding="utf-8", errors="replace")))
    return parts, built


def scan_app_sources(root: pathlib.Path, pages: list[pathlib.Path]) -> list[str]:
    """Run UI-21 and UI-22 on each app's own source files; a page with no manifest is its own source.

    Args:
        root: repository root Path.
        pages: the app HTML pages found.

    Returns:
        List of finding strings.
    """
    parts, built = _manifest_parts(root)
    out: list[str] = []
    for kind, rel, text in parts:
        if kind == "css":
            out += scan_css_scale(rel, text)
        else:
            out += scan_inline_spacing(rel, text)
    for page in pages:
        if page.resolve() in built:
            continue
        rel = page.relative_to(root).as_posix()
        text = page.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", text, re.I | re.S):
            start = text[:m.start(1)].count("\n")
            out += [_shift_line(f, start) for f in scan_css_scale(rel, m.group(1))]
        out += scan_inline_spacing(rel, text)
    return out


def scan_html(rel_path: str, text: str) -> list[str]:
    """Audit one HTML app file against UI-1 through UI-20 and UI-23 through UI-26 and return finding strings.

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
    if RE_ADMIN_TITLE.search(_strip_script_line_comments(no_comments)):
        findings.append(f'{rel_path}:1: UI-16 internal role title ("the Administrator") forbidden in external app UI')
    if RE_BIG_DATA_URI.search(no_comments):
        findings.append(f'{rel_path}:1: UI-17 base64 data-URI payload over 20 KB (use inline SVG or a separate file)')
    findings.extend(_top_bar_findings(rel_path, no_comments))
    findings.extend(scan_static_layout(rel_path, text))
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


def _normalize_declared_out(raw_out: str) -> str:
    """Normalize manifest bundle output paths (.ps1 -> .txt, strip ./ and scripts/gov/) to paste/<Name>.txt."""
    cleaned = re.sub(r"^(?:\./)+", "", raw_out.replace("\\", "/").strip())
    cleaned = re.sub(r"^(?:scripts/gov/)?paste/", "paste/", cleaned, flags=re.I)
    return re.sub(r"\.(?:ps1|txt)$", ".txt", cleaned, flags=re.I)


def _check_bundle_meta(bundles: list, prod_name: str) -> tuple[list[str], set[str]]:
    """Validate Proper-Case bundle output stems and clean Title Case titles (UI-15).

    Args:
        bundles: list of bundle configuration dictionaries from paste_bundles.json.
        prod_name: canonical product or application name from application metadata.

    Returns:
        Tuple of (UI-15 finding strings, set of normalized declared paste paths).
    """
    findings: list[str] = []
    declared: set[str] = set()
    prod_word = prod_name.strip() if re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", prod_name.strip()) else ""
    for bundle in bundles:
        if not isinstance(bundle, dict):
            continue
        raw_out = str(bundle.get("out", "")).replace("\\", "/").strip()
        if RE_PASTE_DECL.fullmatch(raw_out):
            norm = _normalize_declared_out(raw_out)
            declared.add(norm)
            stem = pathlib.PurePosixPath(norm).stem
            if not stem[:1].isupper():
                findings.append(f"scripts/paste_bundles.json:1: UI-15 bundle out '{raw_out}' must start with uppercase Proper Case")
        title = str(bundle.get("title", "")).strip()
        if title:
            if RE_BAD_BUNDLE_TITLE.search(title):
                findings.append(f"scripts/paste_bundles.json:1: UI-15 bundle title '{title}' contains internal dev/round jargon")
            if prod_word and re.match(rf"^{re.escape(prod_word.lower())}\b", title) and not title.startswith(prod_word):
                findings.append(f"scripts/paste_bundles.json:1: UI-15 bundle title '{title}' uses lowercase '{prod_word.lower()}' instead of '{prod_word}'")
    return findings, declared


def _is_git_tracked(root: pathlib.Path, rel: str) -> bool:
    """Return True if root is not a git repo or rel is tracked by git.

    Args:
        root: repository root Path.
        rel: POSIX relative file path inside root.

    Returns:
        True when rel is tracked in git (or when root has no .git dir).
    """
    if not (root / ".git").exists():
        return True
    proc = subprocess.run(["git", "-C", str(root), "ls-files", "--error-unmatch", rel], capture_output=True, check=False)
    return proc.returncode == 0


def _is_standalone_paste(root: pathlib.Path, rel: str) -> bool:
    """Return True when rel points to an existing tracked non-Anax Proper-Case standalone script file.

    Args:
        root: repository root Path.
        rel: normalized relative paste path such as 'paste/Ion-script.txt'.

    Returns:
        True if the file exists without an Anax .sha256.json sidecar or round/old markers.
    """
    target = root / rel
    if not target.is_file() or not _is_git_tracked(root, rel):
        return False
    stem = target.stem
    if not stem[:1].isupper() or re.search(r"(?i)[-_](?:r\d+|round|probe|deploy|old)(?=[-_]|$)", stem):
        return False
    sidecars = (target.with_suffix(".ps1.sha256.json"), target.with_suffix(".sha256.json"), root / f"{rel}.sha256.json")
    return not any(p.is_file() for p in sidecars)


def _check_round_links(root: pathlib.Path, data: object) -> list[str]:
    """Verify bundle naming, clean titles, and README.md/go.md links against paste_bundles.json (UI-15).

    Args:
        root: repository root Path.
        data: parsed scripts/paste_bundles.json dictionary.

    Returns:
        List of UI-15 finding strings.
    """
    if not isinstance(data, dict):
        return []
    bundles = data.get("bundles") if isinstance(data.get("bundles"), list) else [data]
    app_meta = data.get("application") if isinstance(data.get("application"), dict) else {}
    prod_name = str(app_meta.get("productName") or app_meta.get("name") or "")
    findings, declared = _check_bundle_meta(bundles, prod_name)
    if not declared:
        return findings
    seen_anywhere: set[str] = set()
    existing = [p for p in (root / "README.md", root / "go.md") if p.is_file()]
    for doc_path in existing:
        found = {"paste/" + m[:-4] + ".txt" for m in RE_PASTE_LINK.findall(doc_path.read_text(encoding="utf-8", errors="replace"))}
        seen_anywhere |= found
        for stale in sorted(found - declared):
            if not _is_standalone_paste(root, stale):
                findings.append(f"{doc_path.name}:1: UI-15 stale paste link '{stale}' not in scripts/paste_bundles.json")
        if len(declared) == 1:
            for missing in sorted(declared - found):
                findings.append(f"{doc_path.name}:1: UI-15 missing link to declared bundle '{missing}'")
    if existing and len(declared) > 1:
        for missing in sorted(declared - seen_anywhere):
            findings.append(f"scripts/paste_bundles.json:1: UI-15 declared bundle '{missing}' not linked in README.md or go.md")
    return findings


# An owner-locked README.md line (the Administrator, 2026-12-07): the HTML comment "<!-- locked: owner YYYY-MM-DD -->"
# alone on a line exempts only the next line from UI-16. A marker without a date, or not alone on its line, does nothing.
RE_LOCKED = re.compile(r"^\s*<!--\s*locked:\s*owner\s+\d{4}-\d{2}-\d{2}\s*-->\s*$")


def _without_locked_lines(text: str) -> str:
    """Return text with each owner-locked line (the line after a RE_LOCKED marker) blanked; the marker stays."""
    lines = text.split("\n")
    for i in range(len(lines) - 1):
        if RE_LOCKED.match(lines[i]):
            lines[i + 1] = ""
    return "\n".join(lines)


def _scan_external_docs(root: pathlib.Path, has_manifest: bool) -> list[str]:
    """Enforce clean DoD Teams cards (TEAMS_CARD.md) and clean GitHub README.md rules (UI-16).

    Args:
        root: repository root Path.
        has_manifest: True when scripts/paste_bundles.json exists in the repository.

    Returns:
        List of UI-16 finding strings.
    """
    findings: list[str] = []
    card_path = root / "docs/TEAMS_CARD.md"
    if card_path.is_file():
        card_text = card_path.read_text(encoding="utf-8", errors="replace")
        for pat, desc in TEAMS_EXT_FORBIDDEN:
            if pat.search(card_text):
                findings.append(f"docs/TEAMS_CARD.md:1: UI-16 Teams card must be written for Teams users; found {desc}")
    readme_path = root / "README.md"
    if (has_manifest or card_path.is_file()) and readme_path.is_file():
        readme_text = _without_locked_lines(readme_path.read_text(encoding="utf-8", errors="replace"))
        for pat, desc in README_CLUTTER_FORBIDDEN:
            if pat.search(readme_text):
                findings.append(f"README.md:1: UI-16 remove {desc} from app README.md")
    return findings


def scan_repo(root: pathlib.Path) -> tuple[list[str], int, int]:
    """Scan all HTML apps, paste_bundles.json, TEAMS_CARD.md, and app README.md under root.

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
    findings.extend(scan_app_sources(root, unique_html))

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
    findings.extend(_scan_external_docs(root, has_manifest=manifest_count > 0))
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
    big_uri = '<img src="data:image/png;base64,' + "A" * 20500 + '">'
    small_uri = '<img src="data:image/png;base64,' + "A" * 500 + '">'
    null_manifest = {"bundles": [{"steps": None, "apps": None}]}
    ok_dim_times = clean.replace("Copy", "Icons (40×40px)")
    return [
        ("UI-17 catches a base64 payload over 20 KB", any("UI-17" in f for f in scan_html("app/d.html", clean + big_uri))),
        ("UI-17 allows a small base64 payload", not any("UI-17" in f for f in scan_html("app/d.html", clean + small_uri))),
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


def _ui16_checks() -> list[tuple[str, bool]]:
    """Return UI-16 unit tests verifying Teams Start Here cards and clean app README.md checks.

    Returns:
        List of (label, passed) boolean test pairs.
    """
    ext_card = (
        "# Demo — Start Here\n\n**Version:** `0.1.0`\n\n## What It Does\n\n"
        "Manage unit tasks cleanly.\n\n## Preview\n\n![Demo — Main Desk](assets/previews/demo-1.png)\n\n"
        "## How to Install\n\n1. In Teams, open **Files** > `Anax/bundles/Demo.txt`.\n\n"
        "## Data Boundary\n\nKeep government data and personal data inside DoD365 and GenAI.mil. "
        "Do not paste unit names, office symbols, site addresses, or real records into public repositories or outside tools.\n"
    )
    ok_readme = (
        "[**Open the script**](paste/Demo.txt)\n\n"
        "The steps to run it are at the top of the script. For the step-by-step test round, open [go.md](go.md).\n"
    )
    manifest = {
        "bundles": [{
            "out": "paste/Demo.txt",
            "title": "Demo 0.1.0 — Workspace Setup",
            "apps": [{"name": "Demo", "mode": "deploy", "start": "S.ps1", "uninstall": "U.ps1"}],
        }]
    }
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app").mkdir()
        (r / "docs").mkdir()
        (r / "scripts").mkdir()
        (r / "scripts/paste_bundles.json").write_text(json.dumps(manifest), encoding="utf-8")
        (r / "README.md").write_text(ok_readme, encoding="utf-8")
        (r / "go.md").write_text("Open paste/Demo.txt\n", encoding="utf-8")
        (r / "docs/TEAMS_CARD.md").write_text(ext_card, encoding="utf-8")
        ok_f, _, _ = scan_repo(r)
        (r / "docs/TEAMS_CARD.md").write_text(
            ext_card + "\nSee github.com/rhope-ops/demo, README.md, docs/MAINTAINER_RUNBOOK.md, "
            "Paste/Demo.TXT, anax/bundles/ion.txt, Anax/bundles/Demo.ps1, External end-user safe, and go.md.\n",
            encoding="utf-8",
        )
        bad_card_f, _, _ = scan_repo(r)
        (r / "docs/TEAMS_CARD.md").write_text(ext_card + "\nCol1 | Col2\n--- | ---\n", encoding="utf-8")
        bad_table_f, _, _ = scan_repo(r)
        (r / "docs/TEAMS_CARD.md").write_text(ext_card, encoding="utf-8")
        (r / "README.md").write_text(ok_readme + "\n### 🔺 Summary\n\nUses pre-pilot fake data.\n", encoding="utf-8")
        bad_readme_f, _, _ = scan_repo(r)
    return [
        ("UI-16 passes TEAMS_CARD.md with DoD365+GenAI.mil Data Boundary and Preview image", ok_f == []),
        ("UI-16 catches GitHub URL, MAINTAINER_RUNBOOK, invalid bundle paths, and meta-label in TEAMS_CARD.md",
         any("GitHub URL" in f for f in bad_card_f) and any("MAINTAINER" in f or "internal doc" in f for f in bad_card_f)
         and any("meta-label" in f for f in bad_card_f) and any("invalid bundle name" in f or "paste path" in f for f in bad_card_f)),
        ("UI-16 catches GFM pipe tables without outer pipes in TEAMS_CARD.md", any("pipe table" in f for f in bad_table_f)),
        ("UI-16 catches triangle emoji and pre-pilot fake data in app README.md", any("UI-16" in f and "README.md" in f for f in bad_readme_f)),
    ]


def _ui16_locked_checks() -> list[tuple[str, bool]]:
    """Verify the owner-locked README.md line: the marker exempts only the next line, and only with a date.

    Returns:
        List of (label, passed) boolean test pairs.
    """
    bad = "Ask the Administrator first."
    marker = "<!-- locked: owner 2026-12-07 -->"
    cases = {"locked": f"# Demo\n\n{marker}\n{bad}\n", "next only": f"# Demo\n\n{marker}\nPlain line.\n{bad}\n",
             "no date": f"# Demo\n\n<!-- locked: owner -->\n{bad}\n"}
    found: dict[str, list[str]] = {}
    for name, readme in cases.items():
        with tempfile.TemporaryDirectory() as tmp:
            r = pathlib.Path(tmp)
            (r / "docs").mkdir()
            (r / "docs/TEAMS_CARD.md").write_text("# Demo\n", encoding="utf-8")
            (r / "README.md").write_text(readme, encoding="utf-8")
            found[name] = [f for f in scan_repo(r)[0] if f.startswith("README.md") and "UI-16" in f]
    return [
        ("UI-16 skips the one owner-locked README.md line", found["locked"] == []),
        ("UI-16 lock covers only the next line", bool(found["next only"])),
        ("UI-16 lock needs the owner date", bool(found["no date"])),
    ]


def _ui16_admin_jargon_checks(clean: str) -> list[tuple[str, bool]]:
    """Verify UI-16 rejects internal role titles and kit/test jargon in UI and docs.

    Args:
        clean: valid Option C baseline HTML string.

    Returns:
        List of (label, passed) boolean test pairs.
    """
    html_bad = scan_html("app/demo.html", clean.replace("</body>", "<p>Ask the Administrator</p></body>"))
    html_js_ok = scan_html("app/demo.html", clean.replace("</body>", "<script>// note for the Administrator\n</script></body>"))
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "docs").mkdir()
        (r / "docs/TEAMS_CARD.md").write_text("# Demo\n\nAsk the Administrator about Kit v1.2.0 first.\n", encoding="utf-8")
        (r / "README.md").write_text("# Demo\n\nAsk the Administrator about Kit kit Kit v1.2.0 PRIVACY_GATE.\n", encoding="utf-8")
        doc_f, _, _ = scan_repo(r)
    return [
        ("UI-16 catches 'the Administrator' in app HTML UI", any("UI-16" in f and "Administrator" in f for f in html_bad)),
        ("UI-16 ignores JS // comments mentioning 'the Administrator'", html_js_ok == []),
        ("UI-16 catches 'the Administrator' and Kit v1.2.0 in TEAMS_CARD.md",
         any("TEAMS_CARD.md" in f and "Administrator" in f for f in doc_f)
         and any("TEAMS_CARD.md" in f and "version tag" in f for f in doc_f)),
        ("UI-16 catches 'the Administrator' and kit/privacy jargon in README.md",
         any("README.md" in f and "Administrator" in f for f in doc_f)
         and any("README.md" in f and "jargon" in f for f in doc_f)),
    ]


def _ui15_checks(clean: str) -> list[tuple[str, bool]]:
    """Return UI-15 unit tests verifying Proper-Case paths, clean titles, and README/go.md links.

    Args:
        clean: valid baseline HTML string for synthetic repository checks.

    Returns:
        List of (label, passed) boolean test pairs.
    """
    m = {
        "bundles": [{
            "out": "./Paste/Demo.TXT",
            "title": "Demo 0.1.0 — Workspace Setup",
            "apps": [{"name": "Demo", "mode": "deploy", "start": "S.ps1", "uninstall": "U.ps1"}],
        }]
    }
    bad_m = {
        "application": {"productName": "Ion"},
        "bundles": [{
            "out": "./paste/ion.ps1",
            "title": "ion 0.9 auto-open app/ Shell v2",
            "apps": [{"name": "Ion", "mode": "deploy", "start": "S.ps1", "uninstall": "U.ps1"}],
        }],
    }
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app").mkdir()
        (r / "paste").mkdir()
        (r / "scripts").mkdir()
        (r / "app/demo.html").write_text(clean, encoding="utf-8")
        (r / "paste/Demo-script.txt").write_text("# standalone\n", encoding="utf-8")
        (r / "paste/Demo-extra.txt").write_text("# with sidecar\n", encoding="utf-8")
        (r / "paste/Demo-extra.sha256.json").write_text("{}\n", encoding="utf-8")
        (r / "paste/Demo-R01-round-r1.txt").write_text("# legacy round\n", encoding="utf-8")
        (r / "paste/Demo-round.txt").write_text("# trailing round\n", encoding="utf-8")
        (r / "paste/Demo_old_v2.txt").write_text("# underscore old\n", encoding="utf-8")
        (r / "scripts/paste_bundles.json").write_text(json.dumps(m), encoding="utf-8")
        (r / "README.md").write_text("Open Paste/Demo.TXT and paste/Demo-script.txt to run.\n", encoding="utf-8")
        (r / "go.md").write_text("Step 1: Paste/Demo.TXT\n", encoding="utf-8")
        ok_findings, _, _ = scan_repo(r)
        (r / "README.md").write_text(
            "Open Paste/Demo-extra.TXT, paste/Demo-R01-round-r1.txt, paste/Demo-round.txt, and paste/Demo_old_v2.txt.\n",
            encoding="utf-8",
        )
        stale_findings, _, _ = scan_repo(r)
        (r / "go.md").write_text("Step 1: follow instructions.\n", encoding="utf-8")
        miss_findings, _, _ = scan_repo(r)
        (r / "scripts/paste_bundles.json").write_text(json.dumps(bad_m), encoding="utf-8")
        meta_findings, _, _ = scan_repo(r)
    return [
        ("UI-15 passes with declared ./Paste/<Name>.TXT case-fold and standalone script", ok_findings == []),
        ("UI-15 rejects mixed-case sidecar, R01, trailing -round, and _old_ links in README.md",
         any("Demo-extra.txt" in f for f in stale_findings) and any("Demo-R01-round-r1.txt" in f for f in stale_findings)
         and any("Demo-round.txt" in f for f in stale_findings) and any("Demo_old_v2.txt" in f for f in stale_findings)),
        ("UI-15 catches missing declared bundle link in go.md", any("UI-15" in f and "go.md" in f for f in miss_findings)),
        ("UI-15 catches ./paste lowercase stem, lowercase prod_word, and auto-open app/ in title",
         any("Proper Case" in f for f in meta_findings) and any("lowercase 'ion'" in f for f in meta_findings)
         and any("jargon" in f for f in meta_findings)),
    ] + _ui16_checks() + _ui16_admin_jargon_checks(clean) + _ui16_locked_checks()


def _manifest_and_repo_checks(clean: str) -> list[tuple[str, bool]]:
    """Run UI-9/UI-10 manifest and synthetic repo scan checks.

    Args:
        clean: valid Option C HTML sample string for synthetic repo check.

    Returns:
        List of (label, passed) check pairs.
    """
    good_manifest = {
        "bundles": [{
            "out": "paste/Demo.ps1",
            "title": "Demo 0.1.0 — Workspace Setup",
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
    chip = '<button class="btn btn-warn" id="topUpdateChip">{}<span>Update</span></button>'
    js_ok = "<script>t = 'Update available (' + 'v' + n + ')';</script>"
    js_bad = "<script>t = 'Update available (' + n + ').';</script>"
    who = '<div id="shellWelcome">Checking sign-in</div>'
    top_ok = clean.replace("</header>", chip.format("") + "</header>").replace("</aside>", who + "</aside>")
    top_chip_icon = clean.replace("</header>", chip.format("<svg></svg>") + "</header>")
    top_who_in_band = clean.replace("</header>", who + "</header>")
    top_checks = [
        ("UI-18..20 pass: chip text only, v prefix, name in rail", scan_html("app/demo.html", top_ok.replace("</body>", js_ok + "</body>")) == []),
        ("UI-18 catches an icon in the Update button", any("UI-18" in f for f in scan_html("app/demo.html", top_chip_icon))),
        ("UI-19 catches a version without v (script)", any("UI-19" in f for f in scan_html("app/demo.html", clean.replace("</body>", js_bad + "</body>")))),
        ("UI-19 catches a bare version in text",
         any("UI-19" in f for f in scan_html("app/demo.html", clean.replace("</main>", "<p>Update available (1.2.3)</p></main>")))),
        ("UI-20 catches the name in the top band", any("UI-20" in f for f in scan_html("app/demo.html", top_who_in_band))),
    ]
    return top_checks + [
        ("clean HTML passes", scan_html("app/demo.html", clean) == []),
        ("UI-1 catches emoji in button", any("UI-1" in f for f in scan_html("app/demo.html", bad_emoji))),
        ("UI-2 catches (Esc) in button", any("UI-2" in f for f in scan_html("app/demo.html", bad_shortcut))),
        ("UI-3 catches '✕ Close' label", any("UI-3" in f for f in scan_html("app/demo.html", bad_close))),
        ("UI-4 catches 'Offline mode'", any("UI-4" in f for f in scan_html("app/demo.html", bad_offline))),
        ("UI-5 catches Sun/Moon specificity bug", any("UI-5" in f for f in scan_html("app/demo.html", bad_sun))),
        ("UI-6 catches floating fixed close", any("UI-6" in f for f in scan_html("app/demo.html", bad_fixed))),
        ("UI-7 catches >4 buttons in action bar", any("UI-7" in f for f in scan_html("app/demo.html", bad_five_btns))),
        ("UI-7 catches >1 primary blue button", any("UI-7" in f for f in scan_html("app/demo.html", bad_two_pri))),
        ("UI-23 catches >1 primary blue button on one screen", any("UI-23" in f for f in scan_html("app/demo.html", bad_two_pri))),
        ("UI-7 catches 2 primary CTAs across modal-box sections", any("UI-7" in f for f in scan_html("app/demo.html", bad_modal_box))),
        ("UI-8 catches missing tutorial", any("UI-8" in f for f in scan_html("app/demo.html", bad_no_tut))),
        ("UI-8 catches <128px tutorial logo", any("UI-8" in f for f in scan_html("app/demo.html", bad_small_logo))),
        ("UI-11 catches negated .disabled assignment", any("UI-11" in f for f in scan_html("app/demo.html", bad_dis_expr))),
    ] + _manifest_and_repo_checks(clean) + _extra_edge_checks(clean) + _layout_rule_checks(clean)


def _has_rule(rule: str, html: str) -> bool:
    """Return True when scan_html reports the rule id for html."""
    return any(rule in f for f in scan_html("app/d.html", html))


def _in_main(clean: str, inner: str, quiet_run: bool = False) -> str:
    """Return the clean fixture with inner markup at the end of <main>; quiet_run makes its Run button secondary."""
    page = clean.replace("</main>", inner + "</main>")
    return page.replace('<button class="btn btn-primary">Run</button>', '<button class="btn">Run</button>') if quiet_run else page


def _screen_rule_checks(clean: str) -> list[tuple[str, bool]]:
    """Return seeded checks for UI-23 (primary per screen), UI-25 (chip tone) and UI-26 (buttons per card).

    Args:
        clean: valid baseline HTML fixture string.

    Returns:
        List of (label, passed) tuples.
    """
    view = '<section class="view-section" id="v{n}">{inner}</section>'
    pri = '<button class="btn btn-primary">Go</button>'
    two_views = _in_main(clean, view.format(n=1, inner=pri) + view.format(n=2, inner=pri), quiet_run=True)
    two_in_view = _in_main(clean, view.format(n=1, inner=pri + pri), quiet_run=True)
    later = view.format(n=1, inner=pri + '<form hidden>' + pri + '</form><div data-screen="2">' + pri + '</div>')
    card5 = '<div class="card">' + '<button class="btn">A</button>' * 5 + '</div>'
    seg = '<div class="seg">' + '<button class="seg-btn">1</button>' * 3 + '</div>'
    card_tools = '<div class="card">' + seg + '<button class="btn">A</button>' * 3 + '<div hidden>' + '<button class="btn">B</button>' * 3 + '</div></div>'
    js_bad = "<script>var h = '<span class=\"chip\">Open</span>';</script>"
    js_ok = "<script>var h = '<span class=\"chip ' + tone + '\">' + t + '</span>';</script>"
    pri_a, pri_b = '<button class="btn btn-primary">A</button>', '<button class="btn btn-primary">B</button>'
    card_hidden = f'<div class="card"><div hidden>{pri_a}</div><div hidden>{pri_b}</div></div>'
    card_actions = f'<div class="card">{pri_a}<div class="card-actions">{pri_b}</div></div>'
    return [
        ("UI-7 (always on) catches 2 primaries in one card, one of them in .card-actions", _has_rule("UI-7", _in_main(clean, card_actions))),
        ("UI-7 counts primaries in [hidden] parts of a card too", _has_rule("UI-7", _in_main(clean, card_hidden))),
        ("UI-23 allows one primary in each of 2 views", not _has_rule("UI-23", two_views)),
        ("UI-23 catches 2 primaries in one view", _has_rule("UI-23", two_in_view)),
        ("UI-23 counts a [hidden] form and a [data-screen] step as states of their own",
         not _has_rule("UI-23", _in_main(clean, later, quiet_run=True))),
        ("UI-25 catches a chip with no tone", _has_rule("UI-25", _in_main(clean, '<span class="chip">Open</span>'))),
        ("UI-25 allows a chip with a tone", not _has_rule("UI-25", _in_main(clean, '<span class="chip chip-warn">Needs review</span>'))),
        ("UI-25 catches a toneless chip in a script string", _has_rule("UI-25", clean.replace("</body>", js_bad + "</body>"))),
        ("UI-25 leaves a chip class built from parts to the browser test", not _has_rule("UI-25", clean.replace("</body>", js_ok + "</body>"))),
        ("UI-26 catches 5 buttons in a card", _has_rule("UI-26", _in_main(clean, card5))),
        ("UI-26 counts a segmented control as one tool and a [hidden] part on its own", not _has_rule("UI-26", _in_main(clean, card_tools))),
    ]


def _layout_rule_checks(clean: str) -> list[tuple[str, bool]]:
    """Return seeded checks for the layout system rules UI-21..UI-26 (one pass and one catch each at least).

    Args:
        clean: valid baseline HTML fixture string.

    Returns:
        List of (label, passed) tuples.
    """
    labels = {
        "label for": '<label for="a1">Title</label><input class="input" id="a1">',
        "field label": '<div class="field"><span class="field-label">Title</span><select class="input"></select></div>',
        "labelledby": '<span id="l2">Notes</span><textarea class="input" aria-labelledby="l2"></textarea>',
        "table cell": '<table><tr><td><input class="input" aria-label="Done count"></td></tr></table>',
        "tool row": '<div class="toolbar"><input type="search" class="input" aria-label="Search sites"></div>',
        "checkbox": '<input type="checkbox" id="c3">',
    }
    bad_labels = {
        "placeholder only": '<input class="input" id="b1" placeholder="Title">',
        "aria-label outside a row": '<select class="input" aria-label="Status"></select>',
        "empty label": '<label for="b3"></label><input class="input" id="b3">',
    }
    sizes_bad = ".a { font-size: 13px; }\n.b { font-size: 0.9rem; }\n.c { font: 600 15px/1.2 x; }"
    sizes_ok = ".a{font-size:12px}.b{font-size:14px}.c{font-size:16px}.d{font-size:24px}.e{font-size:32px}.f{font-size:0.875rem} /* 13px */"
    spacing_bad = '<div style="margin-top: 8px"></div><p style=\'gap:4px\'></p>'
    spacing_ok = 'x = \'<i style="width:40%"></i>\'; el.style.width = w;'
    checks = _screen_rule_checks(clean) + [
        ("UI-21 catches 13px, 0.9rem and a 15px font shorthand", len(scan_css_scale("app/src/d.css", sizes_bad)) == 3),
        ("UI-21 allows 12/14/16/24/32 px and 0.875rem", scan_css_scale("app/src/d.css", sizes_ok) == []),
        ("UI-22 catches style= margin and a script .style.padding",
         len(scan_inline_spacing("app/src/d.body.html", spacing_bad)) == 2
         and len(scan_inline_spacing("app/src/d.js", "el.style.paddingLeft = '4px';")) == 1),
        ("UI-22 allows style= width and a script .style.width", scan_inline_spacing("app/src/d.js", spacing_ok) == []),
    ]
    for name, html in labels.items():
        checks.append((f"UI-24 accepts a control named by {name}", not _has_rule("UI-24", _in_main(clean, html))))
    for name, html in bad_labels.items():
        checks.append((f"UI-24 catches {name}", _has_rule("UI-24", _in_main(clean, html))))
    return checks + _layout_repo_checks(clean)


def _layout_repo_checks(clean: str) -> list[tuple[str, bool]]:
    """Check that UI-21 and UI-22 read the app's own sources from the build manifest, not the built page.

    Args:
        clean: valid baseline HTML fixture string.

    Returns:
        List of (label, passed) tuples.
    """
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app/src").mkdir(parents=True)
        (r / "app/demo.html").write_text(clean.replace("</style>", ".shell-x { font-size: 13px; }\n</style>"), encoding="utf-8")
        (r / "app/src/demo.manifest.json").write_text(json.dumps({"slug": "demo", "output": "app/demo.html"}), encoding="utf-8")
        (r / "app/src/demo.css").write_text(".a { font-size: 14px; }\n.b { font-size: 18px; }\n", encoding="utf-8")
        (r / "app/src/demo.body.html").write_text('<div class="card" style="padding: 8px"></div>\n', encoding="utf-8")
        (r / "app/src/demo.js").write_text("// none\n", encoding="utf-8")
        found, _, _ = scan_repo(r)
        (r / "app/src/demo.manifest.json").unlink()
        own, _, _ = scan_repo(r)
    forms = {"ui-system: 2": 2, "  UI-System :  2   # on the layout system": 2, "# ui-system: 2": 0, "": 0,
             "ui-system = 2": "error", "ui-system: two": "error", "ui_system: 2": "error", "ui-system: 2\nui-system: 2": "error"}
    levels = {}
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        for text, _ in forms.items():
            (r / ".check").write_text("profile: dod\n" + text + "\n", encoding="utf-8")
            try:
                levels[text] = ui_system_level(r)
            except ValueError as err:
                levels[text] = "error" if str(err).startswith(".check:") and "bad ui-system line" in str(err) else str(err)
    return [
        ("ui-system: case, spaces and a comment accepted; =, a word, ui_system and a second line fail naming the line",
         levels == forms),
        ("is_layout_finding picks UI-21..UI-26 only",
         is_layout_finding("a.css:1: UI-21 font") and not is_layout_finding("a.html:1: UI-7 bar") and not is_layout_finding("a:1: UI-2 x")),
        ("UI-21 names the app CSS line, not the shell in the built page",
         any(f.startswith("app/src/demo.css:2: UI-21") for f in found) and not any("UI-21" in f and "app/demo.html" in f for f in found)),
        ("UI-22 names the app body file", any(f.startswith("app/src/demo.body.html:1: UI-22") for f in found)),
        ("UI-21 reads a page with no manifest as its own source", any("UI-21" in f and f.startswith("app/demo.html") for f in own)),
    ]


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
    root = args.root.resolve()
    try:
        enforced = ui_system_level(root) >= UI_SYSTEM_ENFORCED
    except ValueError as err:
        print(f"APP UI FAIL: {err}")
        return 1
    found, h_cnt, m_cnt = scan_repo(root)
    warns = [] if enforced else [f for f in found if is_layout_finding(f)]
    findings = [f for f in found if f not in warns]
    for line in findings:
        print(line)
    for line in warns:
        print(f"WARN  {line}")
    if warns:
        print(f"note: {len(warns)} layout finding(s) (UI-21..UI-26) are warnings here; `ui-system: 2` in .check makes them fail")
    if findings:
        print(f"APP UI FAIL: {len(findings)} finding(s) across {h_cnt} HTML file(s), {m_cnt} manifest(s)")
        return 1
    print(f"APP UI PASS: {h_cnt} HTML file(s), {m_cnt} manifest(s) checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
