#!/usr/bin/env python3
"""Assemble self-contained Option C HTML desktop WebUIs from app/src/* and docs/templates/app-shell/*.

Usage:
    python3 scripts/build_app_html.py [ROOT]          # write app/*.html / engine/admin/*.html from manifests
    python3 scripts/build_app_html.py --check [ROOT]  # verify built HTML files match manifests and shell partials
    python3 scripts/build_app_html.py --test          # run self-test; prints APP BUILD TEST PASS

Inputs: app/src/<slug>.manifest.json (+ .css/.body.html/.js), engine/admin/src/<slug>.manifest.json,
docs/templates/app-shell/*, and brand mark SVGs (docs/brand/marks/<mark>/ or assets/logo/).
Outputs: Self-contained zero-dependency offline HTML WebUI files at each manifest's declared output path.
The page's <html> gets data-ui-system="2" when the repo's .check has `ui-system: 2` (the shell's scoped layout rules
then apply; see ui_system_level).
Standard library only.
Prevents: Hand-edited HTML drift, duplicated 1,000+ LOC shell boilerplate, base64 URIs (NIPR-5), and
broken theme/tutorial/button styling across Rhope-Ops desktop WebUIs.
Network: none.
Writes: Declared output HTML files unless --check is passed (self-test writes temporary folders only).
Credentials: none.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import pathlib
import re
import sys
import tempfile
import urllib.parse

KIT_ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST_GLOBS = ("app/src/*.manifest.json", "engine/admin/src/*.manifest.json")
UI_SYSTEM_ENFORCED = 2
# The opt-in line of the layout system in .check: `ui-system: 2` (any key case, spaces, a trailing # comment).
RE_UI_SYSTEM_KEY = re.compile(r"^\s*ui[\s_-]*system\b", re.I)
RE_UI_SYSTEM_LINE = re.compile(r"^\s*ui-system\s*:\s*(\d+)\s*(?:#.*)?$", re.I)


def ui_system_level(root: pathlib.Path) -> int:
    """Return the `ui-system: <n>` level of root/.check (0 when the file has no such line).

    Level 2 or more puts the app on the layout system: the build marks <html data-ui-system="2"> (the shell's scoped
    rules apply) and UI-21..UI-26 and scripts/check_app_layout.py fail on findings instead of warning.

    Args:
        root: repository root Path.

    Returns:
        The level, a whole number.

    Raises:
        ValueError: naming the line, for any other form of the key (`=`, no colon, a word, a second line): fail closed.
    """
    path = root / ".check"
    if not path.is_file():
        return 0
    level = None
    for no, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if line.lstrip().startswith("#") or not RE_UI_SYSTEM_KEY.match(line):
            continue
        m = RE_UI_SYSTEM_LINE.match(line)
        if not m or level is not None:
            why = "a second ui-system line" if m else "write it as `ui-system: 2`"
            raise ValueError(f".check:{no}: bad ui-system line {line.strip()!r} ({why})")
        level = int(m.group(1))
    return level or 0
RE_XML_DECL = re.compile(r"<\?xml[^>]*\?>\s*", re.I)
RE_SVG_OPEN = re.compile(r"<svg\b([^>]*)>", re.I)
RE_SVG_DROP_ATTR = re.compile(r"""\s+(?:class|width|height|aria-hidden)\s*=\s*(?:"[^"]*"|'[^']*')""", re.I)


def find_shell_dir(root: pathlib.Path) -> pathlib.Path:
    """Locate docs/templates/app-shell under root, falling back to KIT_ROOT.

    Args:
        root: repository root Path being built or checked.

    Returns:
        Path to the directory holding palette.css, shell-option-c.css, shell-chrome.html, and shell-runtime.js.
    """
    local_dir = root / "docs/templates/app-shell"
    if local_dir.is_dir():
        return local_dir
    return KIT_ROOT / "docs/templates/app-shell"


def _find_svg(search_dirs: list[pathlib.Path], names: list[str]) -> str:
    """Return raw UTF-8 SVG text for the first existing filename across search_dirs, or fallback SVG.

    Args:
        search_dirs: ordered list of candidate mark directories to probe.
        names: preferred SVG filenames in fallback order.

    Returns:
        Raw UTF-8 SVG markup string.
    """
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return candidate.read_text(encoding="utf-8").strip()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<rect x="2" y="2" width="60" height="60" rx="12" fill="#00308F"/>'
        '<circle cx="32" cy="32" r="16" fill="none" stroke="#FFFFFF" stroke-width="4"/></svg>'
    )


# Coordinates only: transform holds scale() and matrix() factors, where 0.05 must not become 0.0.
RE_SVG_GEOM = re.compile(r'\b(d|points|cx|cy|r|rx|ry|x|y|x1|y1|x2|y2)="([^"]*)"')
RE_LONG_DECIMAL = re.compile(r"(\d\.\d)\d+")

RE_SVG_PATH_D = re.compile(r'(<path\b[^>]*?\sd=")([^"]*)(")')
RE_POLY_ONLY = re.compile(r"^[MLZz\s\d.,eE+-]+$")
RE_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
# Largest shape error the logo may take: 0.05 of a 512 view box is 0.0125 px at 128 px (the tiles are polylines with a vertex
# about every 0.9 units on a curve, so most vertices lie on a straight line within this error).
LOGO_PATH_TOLERANCE = 0.05


def _rdp(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """Reduce a polyline with the Ramer-Douglas-Peucker rule (iterative, keeps both end points).

    Args:
        pts: points of one open polyline.
        eps: largest allowed distance between the original points and the reduced line.

    Returns:
        The kept points, in order.
    """
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        lo, hi = stack.pop()
        ax, ay = pts[lo]
        bx, by = pts[hi]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        far, far_i = -1.0, lo
        for i in range(lo + 1, hi):
            px, py = pts[i]
            dist = abs(dx * (ay - py) - (ax - px) * dy) / length if length else math.hypot(px - ax, py - ay)
            if dist > far:
                far, far_i = dist, i
        if far > eps:
            keep[far_i] = True
            stack += [(lo, far_i), (far_i, hi)]
    return [p for p, k in zip(pts, keep, strict=True) if k]


def _simplify_path_d(d: str) -> str:
    """Drop vertices that lie on a straight line inside LOGO_PATH_TOLERANCE from one path "d" value.

    Args:
        d: path data.

    Returns:
        New path data, or d itself when it has curves, relative commands or anything but M, L and Z.
    """
    if not RE_POLY_ONLY.match(d) or re.search(r"[eE]", d):
        return d
    out = []
    for sub in re.findall(r"[Mm][^Mm]*", d):
        if sub[0] != "M" or re.search(r"[ml]", sub):
            return d
        nums = [float(n) for n in RE_NUMBER.findall(sub)]
        if len(nums) < 6 or len(nums) % 2:
            return d
        pts = list(zip(nums[0::2], nums[1::2], strict=True))
        closed = sub.rstrip().endswith(("Z", "z"))
        kept = _rdp(pts, LOGO_PATH_TOLERANCE)
        out.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in kept) + (" Z" if closed else ""))
    return " ".join(out)


def optimize_svg(svg_text: str) -> str:
    """Apply the logo optimization standard to SVG text: drop straight-line vertices, then cut geometry decimals.

    The standard (docs/standards/logo-optimization.md): vertex tolerance LOGO_PATH_TOLERANCE (0.05 of a 512 view box), 1 decimal
    on coordinates, transform factors untouched. A kit mark that was optimized at its source comes back unchanged (no-op).

    Args:
        svg_text: SVG file contents.

    Returns:
        The optimized SVG text.
    """
    out = svg_text
    # One pass can leave a vertex that the cut decimals made collinear, so the pass repeats until the text holds still
    # (2 passes for every kit mark). The result is a fixed point: a second call returns it unchanged.
    for _ in range(8):
        # Straight-line vertices of the polyline paths go first (full precision), then the decimals are cut.
        step = RE_SVG_PATH_D.sub(lambda m: m.group(1) + _simplify_path_d(m.group(2)) + m.group(3), out)
        # Geometry cut to 1 decimal (0.1 of a 512 view box is 0.025 px at 128 px): the USAF tiles were about 84 KB each, and
        # a paste near the 3,000,000-byte content check limit (Ion) went over it with 2 of them.
        step = RE_SVG_GEOM.sub(lambda m: m.group(1) + '="' + RE_LONG_DECIMAL.sub(r"\1", m.group(2)) + '"', step)
        if step == out:
            break
        out = step
    return out


def _prep_inline_svg(svg_text: str, css_class: str, width: int, height: int) -> str:
    """Normalize an SVG element with target class, explicit pixel dimensions, and aria-hidden.

    Args:
        svg_text: raw SVG file contents.
        css_class: CSS class attribute to attach to the root <svg> element.
        width: rendered width in pixels.
        height: rendered height in pixels.

    Returns:
        Inline <svg ...> markup with XML declaration stripped.
    """
    cleaned = optimize_svg(RE_XML_DECL.sub("", svg_text).strip())

    # Inject explicit class, width, height, and aria-hidden on root <svg> open tag.
    def _rewrite(match: re.Match[str]) -> str:
        attrs = RE_SVG_DROP_ATTR.sub("", match.group(1)).strip()
        prefix = f" {attrs}" if attrs else ""
        return f'<svg{prefix} class="{css_class}" width="{width}" height="{height}" aria-hidden="true">'

    return RE_SVG_OPEN.sub(_rewrite, cleaned, count=1)


def _format_band_title(app_name: str, subtitle: str) -> str:
    """Build the two-line top band name block, as the Anax window band shows it (no version).

    Line 1 is the app name (shown in capitals by the shell CSS); line 2 is the subtitle, muted.
    A subtitle that starts with the app name loses that repeated prefix.

    Args:
        app_name: short canonical application name.
        subtitle: short descriptor of the workspace.

    Returns:
        HTML for the band-title element: a band-name span, then a band-sub span when a subtitle exists.
    """
    name = app_name.strip()
    sub = subtitle.strip()
    prefix_re = re.compile(rf"^{re.escape(name)}(?:\s+[-:·]*\s*|\s*[-:·]+\s*)", re.I)
    if sub and name:
        trimmed = prefix_re.sub("", sub).strip()
        if trimmed:
            sub = trimmed
    out = f'<span class="band-name">{html.escape(name)}</span>'
    if sub and sub.lower() != name.lower():
        out += f'<span class="band-sub">{html.escape(sub)}</span>'
    return out


def _render_nav_items(nav_items: list[dict]) -> str:
    """Render semantic navigation rail buttons from manifest navItems metadata.

    Args:
        nav_items: list of nav item dicts holding id, label, optional badgeId, and optional default flag.

    Returns:
        Rendered HTML string of <button class="rail-nav-btn"> entries.
    """
    if not nav_items:
        nav_items = [{"id": "home", "label": "Home", "default": True}]
    has_default = any(bool(item.get("default")) for item in nav_items)
    rows: list[str] = []
    for idx, item in enumerate(nav_items):
        vid = html.escape(str(item.get("id", f"view{idx}")))
        lbl = html.escape(str(item.get("label", vid)))
        active = bool(item.get("default")) or (not has_default and idx == 0)
        cls = "rail-nav-btn is-active" if active else "rail-nav-btn"
        cur = ' aria-current="page"' if active else ""
        badge_id = str(item.get("badgeId", "")).strip()
        badge_html = f'<span class="rail-badge" id="{html.escape(badge_id)}">0</span>' if badge_id else ""
        rows.append(
            f'<button type="button" class="{cls}" data-view="{vid}"{cur}>'
            f"<span>{lbl}</span>{badge_html}</button>"
        )
    return "\n          ".join(rows)


def _read_part(manifest_dir: pathlib.Path, explicit: object, fallback_name: str) -> str:
    """Read optional app-specific source fragment from manifest_dir."""
    if isinstance(explicit, str) and explicit.strip():
        target = (manifest_dir / explicit.strip()).resolve()
        if target.is_file():
            return target.read_text(encoding="utf-8")
    fb = manifest_dir / fallback_name
    return fb.read_text(encoding="utf-8") if fb.is_file() else ""


def _resolve_version(root: pathlib.Path, data: dict) -> str:
    """Resolve app version from manifest data or repository VERSION file."""
    ver = str(data.get("version", "")).strip()
    if ver:
        return "v" + ver.lstrip("vV")  # a "v" before every version shown (the Administrator, 2026-12-08)
    ver_file = root / "VERSION"
    if ver_file.is_file():
        return "v" + ver_file.read_text(encoding="utf-8").strip().lstrip("v")
    return "v0.1.0"


def _has_svg(search_dirs: list[pathlib.Path], name: str) -> bool:
    """Tell whether name exists in any of search_dirs.

    Args:
        search_dirs: ordered list of candidate mark directories.
        name: SVG file name.

    Returns:
        True when the file is found.
    """
    return any((d / name).is_file() for d in search_dirs)


def _load_brand_svgs(root: pathlib.Path, mark: str) -> dict[str, str]:
    """Load the 4 inline logo SVGs plus non-base64 favicon tag for mark.

    Args:
        root: repository root Path containing brand asset directories.
        mark: Greek mark identifier (e.g., alpha, delta, gamma).

    Returns:
        Dictionary mapping TOP_LOGO_LIGHT, TOP_LOGO_DARK, TUT_LOGO_LIGHT, TUT_LOGO_DARK, and FAVICON_TAG.
    """
    dirs = [
        root / "docs/brand/marks" / mark,
        root / "assets/logo",
        root / "assets",
        root / "app/src/marks" / mark,
        KIT_ROOT / "docs/brand/marks" / mark,
    ]
    top_light = _find_svg(dirs, [f"{mark}-app-element-white.svg", f"{mark}-app-white.svg", f"{mark}-app-blue.svg"])
    top_dark = _find_svg(dirs, [f"{mark}-app-element-blue.svg", f"{mark}-app-blue.svg"])
    # Tutorial hero logo (docs/brand/tiles.json roles tutorial_light / tutorial_dark): only the USAF tiles.
    # No fallback to an app tile: a missing file stops the build (R56: Kanon showed the white app tile).
    missing = [n for n in (f"{mark}-usaf-light.svg", f"{mark}-usaf.svg") if not _has_svg(dirs, n)]
    if missing:
        raise SystemExit(
            "FAIL tutorial logo missing: " + ", ".join(missing) + ". Copy it from the kit docs/brand/marks/"
            + mark + "/ into assets/logo/."
        )
    tut_light = _find_svg(dirs, [f"{mark}-usaf-light.svg"])
    tut_dark = _find_svg(dirs, [f"{mark}-usaf.svg"])
    fav_svg = _find_svg(dirs, [f"{mark}-app-blue.svg", f"{mark}-app-element-blue.svg"])
    fav_clean = RE_XML_DECL.sub("", fav_svg).strip()
    fav_href = "data:image/svg+xml," + urllib.parse.quote(fav_clean, safe="")
    return {
        "TOP_LOGO_LIGHT": _prep_inline_svg(top_light, "band-logo logo-light", 40, 40),
        "TOP_LOGO_DARK": _prep_inline_svg(top_dark, "band-logo logo-dark", 40, 40),
        "TUT_LOGO_LIGHT": _prep_inline_svg(tut_light, "tut-logo logo-light", 128, 128),
        "TUT_LOGO_DARK": _prep_inline_svg(tut_dark, "tut-logo logo-dark", 128, 128),
        "FAVICON_TAG": f'<link rel="icon" type="image/svg+xml" href="{fav_href}">',
    }


def render_from_manifest(root: pathlib.Path, manifest_path: pathlib.Path) -> tuple[pathlib.Path, str]:
    """Compile one self-contained HTML output string and target Path from a manifest JSON file.

    Args:
        root: repository root Path.
        manifest_path: path to <slug>.manifest.json.

    Returns:
        Tuple of (resolved output HTML Path, deterministic rendered UTF-8 HTML content).
    """
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    slug = str(data.get("slug") or manifest_path.name.replace(".manifest.json", "")).strip()
    app_name = str(data.get("appName") or slug.capitalize()).strip()
    subtitle = str(data.get("subtitle") or "Desktop Workspace").strip()
    version = _resolve_version(root, data)
    mark = str(data.get("mark") or "core").strip().lower()
    out_rel = str(data.get("output") or f"app/{slug}.html").strip()
    shell_dir = find_shell_dir(root)
    chrome = (shell_dir / "shell-chrome.html").read_text(encoding="utf-8")
    md = manifest_path.parent
    runtime_manifest = json.dumps({
        "appName": app_name,
        "slug": slug,
        "version": version,
        "tutorialSteps": data.get("tutorialSteps") or [],
    }, sort_keys=True, ensure_ascii=False)
    svgs = _load_brand_svgs(root, mark)
    zip_js = (shell_dir / "zip-store.js").read_text(encoding="utf-8") if data.get("includeZipStore") else ""
    subs = {
        "HTML_TITLE": html.escape(f"{app_name} - {version}"),
        "UI_SYSTEM_ATTR": f' data-ui-system="{UI_SYSTEM_ENFORCED}"' if ui_system_level(root) >= UI_SYSTEM_ENFORCED else "",
        "APP_NAME": html.escape(app_name),
        "BAND_TITLE": _format_band_title(app_name, subtitle),
        "NAV_ITEMS": _render_nav_items(list(data.get("navItems") or [])),
        "RAIL_STATUS": html.escape(str(data.get("railStatus") or "")),
        "TOKENS_CSS": (shell_dir / "palette.css").read_text(encoding="utf-8").strip(),
        "SHELL_CSS": (shell_dir / "shell-option-c.css").read_text(encoding="utf-8").strip(),
        "APP_CSS": _read_part(md, data.get("css"), f"{slug}.css").strip(),
        "BODY_HTML": _read_part(md, data.get("body"), f"{slug}.body.html").strip(),
        "EXTRA_SETTINGS_FIELDS": str(data.get("extraSettingsHtml") or "").strip(),
        "HELP_EXTRA_HTML": str(data.get("helpExtraHtml") or "").strip(),
        "MANIFEST_JSON": runtime_manifest.replace("</", "<\\/"),
        "ZIP_JS": zip_js.strip(),
        "RUNTIME_JS": (shell_dir / "shell-runtime.js").read_text(encoding="utf-8").strip(),
        "APP_JS": _read_part(md, data.get("js"), f"{slug}.js").strip(),
        **svgs,
    }
    banner = (
        f"<!-- GENERATED FILE: assembled by scripts/build_app_html.py from "
        f"{manifest_path.relative_to(root).as_posix()} and docs/templates/app-shell/*. "
        f"Do not edit directly. -->\n"
    )
    rendered = re.sub(r"\{\{([A-Z0-9_]+)\}\}", lambda m: subs.get(m.group(1), m.group(0)), chrome)
    return root / out_rel, banner + rendered.rstrip() + "\n"


def discover_manifests(root: pathlib.Path) -> list[pathlib.Path]:
    """Return sorted list of <slug>.manifest.json files under app/src/ and engine/admin/src/.

    Args:
        root: repository root Path.

    Returns:
        Sorted list of discovered manifest Paths.
    """
    found: list[pathlib.Path] = []
    for pattern in MANIFEST_GLOBS:
        found.extend(sorted(root.glob(pattern)))
    return [p for p in found if p.is_file()]


def process_repo(root: pathlib.Path, check_only: bool) -> tuple[int, list[str]]:
    """Build or verify all HTML outputs under root against their manifests.

    Args:
        root: repository root Path.
        check_only: when True, do not write files; report mismatches as errors.

    Returns:
        Tuple of (manifest count, list of error strings).
    """
    manifests = discover_manifests(root)
    errors: list[str] = []
    for mpath in manifests:
        out_path, expected = render_from_manifest(root, mpath)
        if check_only:
            actual = out_path.read_text(encoding="utf-8") if out_path.is_file() else ""
            if actual != expected:
                errors.append(f"{out_path.relative_to(root).as_posix()}: stale or missing (run python3 scripts/build_app_html.py)")
        else:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(expected, encoding="utf-8", newline="\n")
    return len(manifests), errors


def self_test() -> int:
    """Run unit tests for shell assembly, double-name header dedup, ZIP inclusion, and --check mode.

    Returns:
        0 when all tests pass, 1 otherwise.
    """
    with tempfile.TemporaryDirectory() as tmp:
        r = pathlib.Path(tmp)
        (r / "app/src").mkdir(parents=True)
        manifest = {
            "appName": "Demo",
            "slug": "demo",
            "subtitle": "Demo Workflow Manager",
            "version": "v1.2.3",
            "mark": "core",
            "includeZipStore": True,
            "navItems": [{"id": "home", "label": "Home", "badgeId": "bHome", "default": True}],
            "tutorialSteps": [{"view": "home", "heading": "This is Demo. Let's get started.", "body": "Welcome."}],
        }
        (r / "app/src/demo.manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (r / "app/src/demo.body.html").write_text('<section id="viewHome" class="view-section"><h1>Demo</h1></section>', encoding="utf-8")
        (r / "app/src/demo.css").write_text(".demo-note { color: var(--usaf-gray); }", encoding="utf-8")
        (r / "app/src/demo.js").write_text("console.log('demo', '{{APP_NAME}}');", encoding="utf-8")
        (r / "assets/logo").mkdir(parents=True)
        for tile in ("core-usaf-light", "core-usaf"):
            (r / "assets/logo" / (tile + ".svg")).write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8" aria-label="{tile}"><rect width="8" height="8"/></svg>',
                encoding="utf-8")
        cnt, errs = process_repo(r, check_only=False)
        out_html = (r / "app/demo.html").read_text(encoding="utf-8")
        _, stale_none = process_repo(r, check_only=True)
        (r / "app/demo.html").write_text("stale", encoding="utf-8")
        _, stale_caught = process_repo(r, check_only=True)
        (r / ".check").write_text("ui-system: 2  # on the layout system\n", encoding="utf-8")
        process_repo(r, check_only=False)
        flagged = (r / "app/demo.html").read_text(encoding="utf-8")
        whoami_src = out_html.split("function showWelcome")[1].split("function initWebBridge")[0]
        checks = [
            ("renders 1 manifest", cnt == 1 and not errs),
            ("inline logo geometry is cut to 1 decimal",
             _prep_inline_svg('<svg viewBox="0 0 8 8"><path d="M1.2345 2.5 L3.98"/></svg>', "x", 8, 8).count('d="M1.2 2.5 L3.9"') == 1),
            ("inline logo transform factors keep their decimals",
             _prep_inline_svg('<svg viewBox="0 0 8 8"><g transform="scale(0.0512) matrix(0.866025 0 0 1 0 0)"/></svg>', "x", 8, 8).count(
                 'transform="scale(0.0512) matrix(0.866025 0 0 1 0 0)"') == 1),
            ("inline logo drops collinear polyline vertices",
             'd="M0.0 0.0 L4.0 0.0 L4.0 4.0 Z"' in _prep_inline_svg('<svg viewBox="0 0 8 8"><path d="M0 0 L1 0 L2 0.01 L3 0 L4 0 L4 4 Z"/></svg>', "x", 8, 8)),
            ("optimize_svg is a fixed point (a second run changes nothing)",
             optimize_svg(optimize_svg('<svg><path d="M0 0.04 L1 0 L2 0.04 L3 0 L4 0.06 L4 4 Z"/></svg>'))
             == optimize_svg('<svg><path d="M0 0.04 L1 0 L2 0.04 L3 0 L4 0.06 L4 4 Z"/></svg>')),
            ("inline logo keeps curve paths as they are",
             _prep_inline_svg('<svg viewBox="0 0 8 8"><path d="M0 0 Q1 1 2 0 L3 0 L4 0 Z"/></svg>', "x", 8, 8).count('d="M0 0 Q1 1 2 0 L3 0 L4 0 Z"') == 1),
            ("tutorial uses the USAF tiles only", 'aria-label="core-usaf-light"' in out_html and "logo-hc-light" not in out_html),
            ("window title is name and version only", "<title>Demo - v1.2.3</title>" in out_html),
            ("band stacks name over deduplicated subtitle, no version",
             '<span class="band-name">Demo</span><span class="band-sub">Workflow Manager</span></div>' in out_html),
            ("preserves word starting with appName", _format_band_title("Ion", "Ionic Workspace")
             == '<span class="band-name">Ion</span><span class="band-sub">Ionic Workspace</span>'),
            ("keeps literal placeholders inside APP_JS", "'{{APP_NAME}}'" in out_html),
            ("zero unexpanded chrome placeholders", "{{BODY_HTML}}" not in out_html),
            ("zero base64 URIs in output HTML", ";base64," not in out_html),
            ("embeds RhopeZip when includeZipStore=true", "RhopeZip" in out_html),
            ("header has welcome status element", 'id="shellWelcome" role="status"' in out_html),
            ("runtime calls /api/whoami", "/api/whoami" in out_html and "signedInUser" in out_html),
            ("welcome text set with textContent only", "innerHTML" not in whoami_src),
            ("welcome uses bridge name texts and hover", "w.welcome" in whoami_src and "w.detail2" in whoami_src),
            ("runtime never stores identity", "localStorage" not in whoami_src),
            ("--check passes on clean output", stale_none == []),
            ("--check fails on modified output", len(stale_caught) == 1),
            ("ui-system: 2 in .check marks <html data-ui-system=\"2\">; no line, no mark",
             '<html lang="en" data-button-style="default" data-ui-system="2">' in flagged
             and '<html lang="en" data-button-style="default">' in out_html),
        ]
    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("ok   " if ok else "FAIL ") + label)
    print("APP BUILD TEST PASS" if not failed else f"APP BUILD TEST FAIL: {', '.join(failed)}")
    return 0 if not failed else 1


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run HTML shell build, check, or self-test.

    Args:
        argv: optional argument list overriding sys.argv[1:].

    Returns:
        Exit status integer (0 on pass, 1 on failure).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify HTML outputs match manifests")
    parser.add_argument("--test", action="store_true", help="run self-test")
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=KIT_ROOT, help="repository root path")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    count, errors = process_repo(args.root.resolve(), check_only=args.check)
    for err in errors:
        print(err)
    if errors:
        print(f"APP BUILD FAIL: {len(errors)} mismatch(es) across {count} manifest(s)")
        return 1
    mode = "CHECK PASS" if args.check else "BUILD PASS"
    print(f"APP BUILD {mode}: {count} manifest(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
