#!/usr/bin/env python3
"""Build the interactive 5-tab Rhope Fleet Shell v2.1 preview HTML from live app sources.

Reads docs/brand/shell-v2.css, docs/brand/shell-v2-spec.html, and sibling app HTML files
(archon, ion, kanon, schima) to output one self-contained preview HTML file with the
Shell v2.1 Spec tab, discreet top-right X End Session control, native FolderBrowserDialog
demo hooks, and a responsive viewport switcher (Full / 1280 px / 960 px / 780 px).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT.parent
SHELL_CSS_PATH = ROOT / "docs" / "brand" / "shell-v2.css"
SPEC_HTML_PATH = ROOT / "docs" / "brand" / "shell-v2-spec.html"
APP_SOURCES = {
    "archon": WORKSPACE / "archon" / "app" / "archon.html",
    "ion": WORKSPACE / "ion" / "app" / "ion.html",
    "kanon": WORKSPACE / "kanon" / "app" / "kanon.html",
    "schima": WORKSPACE / "schima" / "app" / "schima.html",
}


def safe_js_string(value: str) -> str:
    """Serialize a string for safe embedding inside an inline HTML script tag.

    Args:
        value: Raw HTML or text content to serialize as a JS string literal.

    Returns:
        JSON-encoded string with closing tag sequences escaped.
    """
    return json.dumps(value).replace("</", "<\\/")


def build_end_session_snippet(app_label: str, is_offline: bool = False) -> str:
    """Return the discreet top-right X End Session button and preview overlay script.

    Args:
        app_label: Human-readable app name shown in Desktop-icon recovery text.
        is_offline: True for pure-HTML offline apps (Schima) without a PowerShell bridge.

    Returns:
        HTML button and inline script snippet to inject before closing body tag.
    """
    msg = (
        f"All changes are saved locally. Close this window. To open {app_label} again, use your bookmark or Desktop icon."
        if is_offline
        else "PowerShell disconnected PnP, saved state, and stopped cleanly. Close this window. "
        f"To open {app_label} again, double-click the {app_label} icon on your Desktop."
    )
    warn = (
        "Make sure you finished or exported any changes on this screen before closing."
        if is_offline
        else "Make sure you saved any open form or edits on this screen. Ending the session stops PowerShell and closes your connection."
    )
    title = "Work Saved Locally" if is_offline else "Session Ended"
    tip = "Close App (work saved locally)" if is_offline else "End Session (stop PowerShell and close)"
    return (
        f'<button type="button" class="end-session-btn" id="btnEndSession" title="{tip}" aria-label="End Session">'
        '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
        '<path d="M18 6 6 18M6 6l12 12"/></svg></button>\n'
        "<script>(function(){\n"
        "  const b=document.getElementById('btnEndSession'); if(!b) return;\n"
        "  function showEnded(){\n"
        "    const v=document.createElement('div'); v.id='sessionEndedVeil'; v.className='session-ended-veil';\n"
        "    const c=document.createElement('div'); c.className='session-ended-card';\n"
        f"    const h=document.createElement('h3'); h.style.cssText='margin:0 0 8px;font-size:18px'; h.textContent={safe_js_string(title)};\n"
        f"    const p=document.createElement('p'); p.style.cssText='margin:0 0 16px;font-size:13px;color:var(--muted)'; p.textContent={safe_js_string(msg)};\n"
        "    const r=document.createElement('button'); r.type='button'; r.className='btn btn-pri btn-sm';\n"
        "    r.id='btnResumePreview'; r.textContent='Resume Preview'; r.addEventListener('click',function(){v.remove();});\n"
        "    c.append(h,p,r); v.appendChild(c); document.body.appendChild(v);\n"
        "  }\n"
        "  b.addEventListener('click',function(){\n"
        "    if(document.getElementById('endConfirmVeil')||document.getElementById('sessionEndedVeil')) return;\n"
        "    const v=document.createElement('div'); v.id='endConfirmVeil'; v.className='session-ended-veil';\n"
        "    const c=document.createElement('div'); c.className='session-ended-card'; c.style.width='440px'; c.style.textAlign='left';\n"
        "    const h=document.createElement('h3'); h.style.cssText='margin:0 0 8px;font-size:18px'; h.textContent='End Session?';\n"
        f"    const p=document.createElement('p'); p.style.cssText='margin:0 0 16px;font-size:13px;color:var(--muted)'; p.textContent={safe_js_string(warn)};\n"
        "    const row=document.createElement('div'); row.style.cssText='display:flex;justify-content:flex-end;gap:8px';\n"
        "    const stay=document.createElement('button'); stay.type='button'; stay.className='btn btn-sm';\n"
        "    stay.id='btnStayOpen'; stay.textContent='Stay Open';\n"
        "    const go=document.createElement('button'); go.type='button'; go.className='btn btn-pri btn-sm';\n"
        "    go.id='btnConfirmEnd'; go.textContent='End Session';\n"
        "    stay.addEventListener('click',function(){v.remove();});\n"
        "    go.addEventListener('click',function(){v.remove(); showEnded();});\n"
        "    row.append(stay,go); c.append(h,p,row); v.appendChild(c); document.body.appendChild(v); stay.focus();\n"
        "  });\n"
        "})();</script>\n"
    )


def build_offline_banner_hook(app_label: str, is_offline: bool) -> str:
    """Return the USAF Gold not-connected banner shown when a bridge app opens via file://.

    Args:
        app_label: Human-readable app name for the Desktop-icon instruction.
        is_offline: True for Schima (which works natively offline and needs no banner).

    Returns:
        Inline script snippet injecting the dismissible Gold banner, or empty string.
    """
    if is_offline:
        return ""
    text = (
        f"Preview / Not Connected — Close this window and double-click the {app_label} icon "
        f"on your Desktop to start {app_label} with live SharePoint and local file access."
    )
    return (
        "<script>(function(){\n"
        "  const m=document.querySelector('.main'); if(!m || document.getElementById('offlineBanner')) return;\n"
        "  const d=document.createElement('div'); d.id='offlineBanner'; d.className='offline-banner';\n"
        f"  const s=document.createElement('span'); s.textContent={safe_js_string(text)};\n"
        "  const b=document.createElement('button'); b.type='button'; b.id='btnDismissBanner'; b.textContent='Dismiss';\n"
        "  b.addEventListener('click',function(){d.remove();}); d.append(s,b); m.insertBefore(d, m.firstChild);\n"
        "})();</script>\n"
    )


def build_folder_picker_hook(app_name: str) -> str:
    """Attach Browse Folder... preview buttons next to folder inputs in Ion.

    Args:
        app_name: Lowercase app key (archon, ion, kanon, or schima).

    Returns:
        Inline script snippet wiring preview folder picker buttons, or empty string.
    """
    targets = {
        "ion": [
            ("txtScanTarget", "D:\\UnitShare\\FY26-Audits"),
            ("txtOutputRoot", "C:\\Local\\IonResults-FY26"),
        ],
    }.get(app_name, [])
    if not targets:
        return ""
    pairs = json.dumps(targets)
    return (
        "<script>(function(){\n"
        f"  const pairs={pairs};\n"
        "  pairs.forEach(function(pair){\n"
        "    const inp=document.getElementById(pair[0]);\n"
        "    if(!inp || inp.dataset.browseWired) return;\n"
        "    inp.dataset.browseWired='1';\n"
        "    const btn=document.createElement('button');\n"
        "    btn.type='button'; btn.className='btn btn-sm';\n"
        "    btn.textContent='Browse Folder...';\n"
        "    btn.setAttribute('data-browse-for', pair[0]);\n"
        "    btn.addEventListener('click',function(){\n"
        "      inp.value=pair[1];\n"
        "      if(typeof toast==='function') toast('FolderBrowserDialog selected '+pair[1]);\n"
        "    });\n"
        "    inp.insertAdjacentElement('afterend', btn);\n"
        "  });\n"
        "})();</script>\n"
    )


def inject_shell_v2(doc: str, shell_css: str, app_name: str) -> str:
    """Apply Shell v2.1 CSS, discreet top-right X button, Gold banner, and folder hooks.

    Args:
        doc: Source HTML document string for one app.
        shell_css: Canonical Shell v2.1 stylesheet contents.
        app_name: Lowercase app key.

    Returns:
        Harmonized HTML document string ready for iframe srcdoc embedding.
    """
    label = app_name.capitalize()
    is_offline = app_name == "schima"
    out = doc.replace("</style>", "\n" + shell_css + "\n</style>", 1)
    snippet = (
        build_end_session_snippet(label, is_offline=is_offline)
        + build_offline_banner_hook(label, is_offline=is_offline)
        + build_folder_picker_hook(app_name)
    )
    return out.replace("</body>", snippet + "</body>", 1)


def _wrapper_css() -> str:
    """Return CSS rules for the outer 5-tab preview switcher chrome.

    Returns:
        CSS text formatted for insertion inside the wrapper style block.
    """
    return "\n  ".join(
        [
            "* { box-sizing:border-box; }",
            "html,body { margin:0; height:100%; font-family:'Segoe UI',system-ui,sans-serif;"
            " background:#08101C; color:#F8FAFC; overflow:hidden; }",
            ".bar { height:44px; display:flex; align-items:center; gap:8px; padding:0 14px;"
            " background:#0B2545; border-bottom:1px solid rgba(255,255,255,.14); overflow-x:auto; }",
            ".bar strong { font-size:13px; letter-spacing:.02em; margin-right:6px; white-space:nowrap; }",
            ".tab { height:30px; padding:0 12px; border-radius:4px; border:1px solid rgba(255,255,255,.22);"
            " background:transparent; color:#E2E8F0; font-size:13px; font-weight:600; cursor:pointer; }",
            ".tab.active { background:#00308F; border-color:#60A5FA; color:#FFFFFF; }",
            ".tab.spec { border-color:#FFCD00; color:#FFD95A; }",
            ".tab.spec.active { background:#00308F; border-color:#FFCD00; color:#FFFFFF; }",
            ".vp-btn { height:26px; padding:0 9px; border-radius:4px; border:1px solid rgba(255,255,255,.22);"
            " background:rgba(255,255,255,.06); color:#CBD5E1; font-size:11px; font-weight:600; cursor:pointer; }",
            ".vp-btn.active { background:#FFFFFF; color:#0B2545; border-color:#FFFFFF; }",
            ".vp-wrap { margin-left:auto; display:flex; align-items:center; gap:6px; }",
            ".stage { width:100%; height:calc(100vh - 44px); display:flex; justify-content:center; background:#0B1220; }",
            "iframe { width:100%; height:100%; border:0; display:block; background:#F2F5F9; transition:width .18s ease; }",
        ]
    )


def render_preview(shell_css: str, spec_template: str, apps: dict[str, str]) -> str:
    """Assemble the complete 5-tab wrapper HTML with responsive viewport switcher.

    Args:
        shell_css: Canonical Shell v2.1 stylesheet text.
        spec_template: Raw HTML template for the Shell v2.1 Spec showcase tab.
        apps: Mapping of app key to harmonized HTML document text.

    Returns:
        Complete self-contained HTML string for the 5-tab interactive preview.
    """
    spec_html = spec_template.replace("/* __SHELL_V2_CSS__ */", shell_css, 1).replace(
        "<!-- __END_SESSION__ -->",
        build_end_session_snippet("Shell v2.1", is_offline=False),
        1,
    )
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
        "<title>Rhope Fleet — Shell v2.1 Standardization Review</title>\n"
        f"<style>\n  {_wrapper_css()}\n</style>\n</head>\n<body>\n"
        "<div class=\"bar\">\n  <strong>Rhope Shell v2.1 Review</strong>\n"
        "  <button class=\"tab spec active\" id=\"t-spec\" onclick=\"pick('spec')\">Shell v2.1 Spec</button>\n"
        "  <button class=\"tab\" id=\"t-archon\" onclick=\"pick('archon')\">Archon</button>\n"
        "  <button class=\"tab\" id=\"t-ion\" onclick=\"pick('ion')\">Ion</button>\n"
        "  <button class=\"tab\" id=\"t-kanon\" onclick=\"pick('kanon')\">Kanon</button>\n"
        "  <button class=\"tab\" id=\"t-schima\" onclick=\"pick('schima')\">Schima</button>\n"
        "  <div class=\"vp-wrap\" title=\"Test responsive rail collapse\">\n"
        "    <button class=\"vp-btn active\" id=\"vp-full\" onclick=\"setVp('100%','vp-full')\">Full</button>\n"
        "    <button class=\"vp-btn\" id=\"vp-1280\" onclick=\"setVp('1280px','vp-1280')\">1280 px</button>\n"
        "    <button class=\"vp-btn\" id=\"vp-960\" onclick=\"setVp('960px','vp-960')\">960 px</button>\n"
        "    <button class=\"vp-btn\" id=\"vp-780\" onclick=\"setVp('780px','vp-780')\">780 px (Collapse)</button>\n"
        "  </div>\n</div>\n"
        "<div class=\"stage\"><iframe id=\"frame\" title=\"Rhope Shell v2.1 Preview\"></iframe></div>\n"
        "<script>\nconst APPS = {\n"
        f"  spec: {safe_js_string(spec_html)},\n"
        f"  archon: {safe_js_string(apps['archon'])},\n"
        f"  ion: {safe_js_string(apps['ion'])},\n"
        f"  kanon: {safe_js_string(apps['kanon'])},\n"
        f"  schima: {safe_js_string(apps['schima'])}\n"
        "};\n"
        "function pick(name) {\n"
        "  document.getElementById('frame').srcdoc = APPS[name];\n"
        "  ['spec','archon','ion','kanon','schima'].forEach(\n"
        "    k => document.getElementById('t-' + k).classList.toggle('active', k === name)\n"
        "  );\n"
        "}\n"
        "function setVp(w, id) {\n"
        "  document.getElementById('frame').style.width = w;\n"
        "  ['vp-full','vp-1280','vp-960','vp-780'].forEach(\n"
        "    k => document.getElementById(k).classList.toggle('active', k === id)\n"
        "  );\n"
        "}\n"
        "pick('spec');\n</script>\n</body>\n</html>\n"
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: build the 5-tab Shell v2.1 fleet preview HTML.

    Args:
        argv: Optional list of command-line arguments; defaults to sys.argv.

    Returns:
        Process exit code (0 on success, 1 if required input files are missing).
    """
    parser = argparse.ArgumentParser(description="Build the 5-tab Rhope Fleet Shell v2.1 preview HTML.")
    parser.add_argument("-o", "--output", required=True, help="Output HTML file path.")
    args = parser.parse_args(argv)
    for req in (SHELL_CSS_PATH, SPEC_HTML_PATH, *APP_SOURCES.values()):
        if not req.exists():
            print(f"ERROR: missing {req}", file=sys.stderr)
            return 1
    shell_css = SHELL_CSS_PATH.read_text(encoding="utf-8")
    spec_tpl = SPEC_HTML_PATH.read_text(encoding="utf-8")
    apps = {name: inject_shell_v2(src.read_text(encoding="utf-8"), shell_css, name) for name, src in APP_SOURCES.items()}
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_preview(shell_css, spec_tpl, apps), encoding="utf-8")
    print(f"BUILT {out_path} bytes={out_path.stat().st_size} tabs=5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
