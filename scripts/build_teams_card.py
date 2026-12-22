#!/usr/bin/env python3
"""Render a DoD Microsoft Teams Start Here card or Announcement HTML from a fleet repo.

Reads a fleet repository's README.md, VERSION (or KIT_VERSION), scripts/paste_bundles.json,
docs/assets/previews/, and AGENTS.md metadata, then fills docs/templates/TEAMS_CARD.md with
a ready-to-post Teams Start Here card (no private GitHub links, go.md, internal dev notes,
raw HTML tables, or Markdown pipe tables).

Input:  --repo-root DIR (default "."), optional --template, --support, --html, --output, --check.
Output: rendered Markdown (or Announcement rich HTML with --html) on stdout or --output, or verified
        with --check (exit 0 when up to date, exit 1 when missing or stale).
Run:    python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md
Check:  python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md --check
HTML:   python3 scripts/build_teams_card.py --repo-root . --html
Page:   python3 scripts/build_teams_card.py --repo-root . --page --output card.html (one file that holds the banner and the app
        picture; one button copies the card with its pictures for a Teams post)
Test:   python3 scripts/build_teams_card.py --test
Standard library only.
Prevents: internal repo/dev leaks in Teams announcements, lowercase script paths, raw table syntax
breaking Teams channel posts, and drifting onboarding instructions across the DoD365 fleet.
Network: none.
Writes: --output file only when --output is given without --check.
Credentials: none.
"""

import argparse
import base64
import difflib
import html as html_lib
import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_TEMPLATE_REL = Path("docs/templates/TEAMS_CARD.md")
DEFAULT_OUTPUT_REL = Path("docs/TEAMS_CARD.md")
MAX_PREVIEWS = 1   # one banner and one app picture for each card (the owner's choice of 2026-12-22, by delegation)
BANNER_REL = Path("docs/assets/readme/banner-light.svg")
MAX_PAGE_BYTES = 1024 * 1024   # 1 MB for one --page file; the limit of a DoD Teams post is not proved, so this is a choice
DEFAULT_SUPPORT = "Ask in the Teams channel **Rhope-Ops**."
DEFAULT_PURPOSE = "Helps unit users complete this workflow inside DoD365."
DEFAULT_AUTHORITY = "DoD365 Standard Connectors"

TEAMS_PITCH_RE = re.compile(r"<!--\s*teams:pitch\s*-->(.*?)<!--\s*/teams:pitch\s*-->", re.DOTALL)
TEAMS_HIGHLIGHTS_RE = re.compile(r"<!--\s*teams:highlights\s*-->(.*?)<!--\s*/teams:highlights\s*-->", re.DOTALL)
SITE_INTRO_RE = re.compile(r"<!--\s*site:intro\s*-->(.*?)<!--\s*/site:intro\s*-->", re.DOTALL)
SUMMARY_ROW_RE = re.compile(r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", re.I | re.S)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TABLE_BLOCK_RE = re.compile(r"<table\b[^>]*>.*?</table>", re.I | re.S)
HTML_TAG_RE = re.compile(r"<[^>]+>")
HEADING_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
TXT_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+\.(?:txt|ps1))\)", re.I)
IMG_MD_RE = re.compile(r"^!\[([^\]]*)\]\(([^)\s]+)\)$")
SAFE_PNG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.png$")
AGENTS_REPO_RE = re.compile(r"^-\s*Repo:\s*(\S+)\s*$", re.MULTILINE)
AGENTS_PURPOSE_RE = re.compile(r"^-\s*Purpose:\s*(.+?)\s*$", re.MULTILINE)
SUPPORT_QUOTE_RE = re.compile(r"^>\s*((?:Have concerns\?|Need help).+?)\s*$", re.MULTILINE)
TEMPLATE_NOTE_RE = re.compile(r"^>\s*Template:.*(?:\r?\n){1,2}", re.MULTILINE)
AUTHORITY_RE = re.compile(r"\b((?:DAFMAN|DAFI|DAFH|AFI|AFMAN|ANGMAN)\s+\d{2}-\d{3,4}(?:\s*\([^)]+\))?)\b")
ENGINE_CLAUSE_RE = re.compile(r"\s*(?:,\s*)?(?:on|using)\s+(?:the\s+)?Anax\s+engine-v\d+\b[^.]*", re.I)
INTERNAL_PAREN_RE = re.compile(
    r"\s*\([^)]*\b(?:engine-v\d+|kit-v\d+|test\s+round|round\s+[a-z]?\d+|pre-pilot|"
    r"phase\s*0|fake\s+data|synthetic\s+(?:test\s+)?data|not\s+tested\s+yet)\b[^)]*\)",
    re.I,
)
SKIP_HIGHLIGHT_LABELS = frozenset({
    "verifiable", "install", "privacy gate", "boundary", "data boundary",
    "credentials", "access", "accessible", "platform",
})
INTERNAL_ROW_NOISE_RE = re.compile(
    r"(?i)(?:github\.com|raw\.githubusercontent\.com|\b(?:go|README)\.md\b|"
    r"docs/(?:SPEC|PRIVACY_GATE|MAINTAINER)|\bpaste/[A-Za-z0-9._-]+\.(?:txt|ps1)\b|"
    r"synthetic\s+(?:test\s+)?data|test\s+round|\bround\s+[a-z]?\d+\b|"
    r"\bthe\s+administrator\b|\bkit\s+kit\b|"
    r"not\s+tested\s+yet|fake\s+data|pre-pilot|anax\.lock|paste_bundles|"
    r"external(?:[- ]end[- ]user)?[- ]safe|engine-v\d+|kit[-\s]+v\d+(?:\.\d+)*|Phase\s*0|PRIVACY_GATE|🔺)"
)


def default_template_path():
    """Return the kit's default TEAMS_CARD.md template path."""
    return Path(__file__).resolve().parent.parent / DEFAULT_TEMPLATE_REL


def read_text_optional(path):
    """Read UTF-8 text from path, or return an empty string if absent."""
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def parse_agents_metadata(agents_text):
    """Extract Repo and Purpose fields from AGENTS.md header lines."""
    repo_m = AGENTS_REPO_RE.search(agents_text)
    purpose_m = AGENTS_PURPOSE_RE.search(agents_text)
    repo = repo_m.group(1).strip() if repo_m else ""
    purpose = purpose_m.group(1).strip() if purpose_m else ""
    return {
        "repo": "" if "{{" in repo else repo,
        "purpose": "" if "{{" in purpose else purpose,
    }


def read_version(repo_root):
    """Read the version string from VERSION or KIT_VERSION in repo_root."""
    for name in ("VERSION", "KIT_VERSION"):
        text = read_text_optional(repo_root / name).strip()
        if text:
            return text.splitlines()[0].strip()
    return "0.1.0"


def extract_authority(readme_text, agents_purpose=""):
    """Extract the governing DAF/AFI authority from README.md or AGENTS.md."""
    for text in (readme_text, agents_purpose):
        match = AUTHORITY_RE.search(text)
        if match:
            return match.group(1)
    return DEFAULT_AUTHORITY


def extract_app_name(readme_text, manifest_data, fallback_name):
    """Return canonical display application name from manifest, heading, or fallback.

    Args:
        readme_text: raw README.md text content.
        manifest_data: parsed paste_bundles.json dict or None.
        fallback_name: repository directory name fallback.

    Returns:
        Canonical application display name string.
    """
    if isinstance(manifest_data, dict):
        app_info = manifest_data.get("application") or {}
        name = str(app_info.get("productName") or app_info.get("name") or "").strip()
        if name:
            return name
    match = HEADING_RE.search(readme_text)
    if match:
        cleaned = HTML_TAG_RE.sub("", match.group(1)).strip()
        if cleaned:
            return cleaned
    return fallback_name


def _clean_prose(text):
    """Strip HTML comments, tags, inline Markdown links, and internal engine/kit clauses from prose."""
    no_comments = HTML_COMMENT_RE.sub("", text)
    no_tags = HTML_TAG_RE.sub("", no_comments)
    no_links = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", no_tags)
    collapsed = " ".join(line.strip() for line in no_links.splitlines() if line.strip()).strip()
    cleaned = INTERNAL_PAREN_RE.sub("", ENGINE_CLAUSE_RE.sub("", collapsed)).strip()
    return re.sub(r"\s+([.,;:])", r"\1", cleaned)


def _is_skippable_intro_line(stripped):
    """Return True for Markdown lines that are not body prose.

    Args:
        stripped: single whitespace-trimmed line from README.md.

    Returns:
        True when the line is non-body markup, badge HTML, or standalone script block text.
    """
    prefixes = (
        "![", "---", "***", "___", "#", ">", "|", "<table", "<tr", "</table",
        "<thead", "</thead", "<tbody", "</tbody", "<tfoot", "</tfoot", "<td", "</td",
        "<th", "</th", "</tr", "The steps to run it are at the top of the script.",
        "For the step-by-step test round, open",
    )
    if stripped.startswith(prefixes):
        return True
    if stripped.startswith("<p><b>") and stripped.endswith("</b></p>"):
        return True
    if re.fullmatch(r"\[[^\]]+\]\([^)]+\)(?:\s*[·|•-]\s*\[[^\]]+\]\([^)]+\))*[.;]?", stripped):
        return True
    return stripped.startswith("**") and stripped.endswith("**") and len(stripped) < 80


def extract_purpose(readme_text, agents_purpose=""):
    """Extract clean Teams-ready purpose prose from README.md or AGENTS.md.

    Args:
        readme_text: raw README.md content.
        agents_purpose: fallback Purpose field text from AGENTS.md.

    Returns:
        Cleaned single-paragraph summary for the What It Does section.
    """
    for block_re in (TEAMS_PITCH_RE, SITE_INTRO_RE):
        match = block_re.search(readme_text)
        if match:
            cleaned = _clean_prose(match.group(1))
            if cleaned:
                return cleaned
    body = HTML_TABLE_BLOCK_RE.sub("", HTML_COMMENT_RE.sub("", readme_text))
    heading_match = HEADING_RE.search(body)
    after_heading = body[heading_match.end():] if heading_match else body
    paragraph = []
    for raw_line in after_heading.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            if paragraph:
                break
            continue
        if _is_skippable_intro_line(stripped):
            if paragraph:
                break
            continue
        paragraph.append(stripped)
    extracted = _clean_prose("\n".join(paragraph))
    fallback = _clean_prose(agents_purpose) if agents_purpose else ""
    return extracted or fallback or DEFAULT_PURPOSE


def extract_highlights(readme_text):
    """Extract up to four benefit-driven highlights for the Teams What It Does section.

    Args:
        readme_text: raw README.md content.

    Returns:
        Formatted Markdown bullet block starting with a newline, or empty string if absent.
    """
    bullets = []
    match = TEAMS_HIGHLIGHTS_RE.search(readme_text)
    if match:
        for line in match.group(1).splitlines():
            cleaned = _clean_prose(re.sub(r"^\s*[-*]\s+", "", line).strip())
            if cleaned and not INTERNAL_ROW_NOISE_RE.search(line) and not INTERNAL_ROW_NOISE_RE.search(cleaned):
                bullets.append(f"- {cleaned}")
    else:
        for raw_label, raw_body in SUMMARY_ROW_RE.findall(readme_text):
            label = _clean_prose(raw_label).rstrip(":")
            body = _clean_prose(raw_body)
            if not label or not body or label.lower() in SKIP_HIGHLIGHT_LABELS:
                continue
            if any(INTERNAL_ROW_NOISE_RE.search(x) for x in (raw_label, label, raw_body, body)):
                continue
            bullets.append(f"- **{label}:** {body}")
    trimmed = bullets[:4]
    return ("\n" + "\n".join(trimmed) + "\n") if trimmed else ""


def _safe_preview_file(previews_root, fname):
    """Return resolved candidate Path only when fname is a non-symlink .png inside previews_root."""
    if not SAFE_PNG_RE.fullmatch(fname):
        return None
    cand = previews_root / fname
    if cand.is_symlink() or not cand.is_file():
        return None
    resolved = cand.resolve()
    return resolved if resolved.is_relative_to(previews_root) else None


def is_png(path):
    """Return True when the file is a whole PNG: signature, first block IHDR and last block IEND."""
    data = Path(path).read_bytes()
    return data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR" and data[-8:-4] == b"IEND"


def preview_problems(repo_root):
    """Return one line for each picture that the card would drop without a word, or show broken.

    Args:
        repo_root: path of the app repo.

    Returns:
        A list of lines: a manifest item with no file name, a file that is missing or not allowed, and a file that is not a PNG.
    """
    previews_dir = Path(repo_root).resolve() / "docs/assets/previews"
    manifest_file = previews_dir / "manifest.json"
    if not manifest_file.is_file():
        return []
    items = json.loads(manifest_file.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        return ["docs/assets/previews/manifest.json is not a list"]
    problems = []
    for number, item in enumerate(items, 1):
        fname = str(item.get("file") or "").strip() if isinstance(item, dict) else ""
        found = _safe_preview_file(previews_dir, fname)
        if not fname:
            problems.append(f"manifest.json item {number} names no file")
        elif not found:
            problems.append(f"{fname}: missing, or not a plain .png file in docs/assets/previews")
        elif not is_png(found):
            problems.append(f"{fname}: not a PNG picture")
    return problems


def build_previews(repo_root, app_name):
    """Build the Preview section from docs/assets/previews/ PNG screenshots when present.

    Args:
        repo_root: resolved repository root Path.
        app_name: canonical application display name.

    Returns:
        Formatted Preview section ending in double newline, or empty string if no PNGs exist.
    """
    root_resolved = Path(repo_root).resolve()
    previews_dir = Path(repo_root) / "docs/assets/previews"
    if previews_dir.is_symlink() or not previews_dir.is_dir():
        return ""
    previews_root = previews_dir.resolve()
    if not previews_root.is_relative_to(root_resolved):
        return ""
    manifest_file = previews_dir / "manifest.json"
    entries = []
    if manifest_file.is_file() and not manifest_file.is_symlink():
        items = json.loads(manifest_file.read_text(encoding="utf-8"))
        for item in (items if isinstance(items, list) else []):
            fname = str(item.get("file") or "").strip() if isinstance(item, dict) else ""
            if _safe_preview_file(previews_root, fname):
                entries.append((
                    fname,
                    str(item.get("title") or "").strip(),
                    str(item.get("caption") or "").strip(),
                ))
    else:
        for png in sorted(previews_dir.glob("*.png")):
            if _safe_preview_file(previews_root, png.name):
                stem_title = re.sub(r"^\d+[-_]*", "", png.stem).replace("-", " ").replace("_", " ").strip().title()
                entries.append((png.name, stem_title or app_name, ""))
    blocks = []
    for fname, raw_title, raw_caption in entries[:MAX_PREVIEWS]:
        title = re.sub(r"[\]\r\n]+", " ", raw_title).strip()
        caption = " ".join(raw_caption.splitlines()).strip()
        line = f"![{app_name} — {title or 'Preview'}](assets/previews/{fname})"
        if title and caption:
            line += f"\n**{title}:** {caption}"
        elif caption:
            line += f"\n{caption}"
        blocks.append(line)
    return ("## Preview\n\n" + "\n\n".join(blocks) + "\n\n") if blocks else ""


def _normalize_bundle_filename(raw_name, app_name=""):
    """Normalize bundle script filename to Proper-Case <Name>.txt.

    Args:
        raw_name: bundle path or filename from manifest or README.
        app_name: canonical application display name.

    Returns:
        Proper-Case `<Name>.txt` filename string.
    """
    stem = Path(raw_name).stem
    app_parts = [p for p in re.split(r"[^A-Za-z0-9]+", app_name) if p]
    clean_app = "".join(p[0].upper() + p[1:] for p in app_parts)
    if clean_app and re.sub(r"[^A-Za-z0-9]", "", stem).lower() == clean_app.lower():
        return f"{clean_app}.txt"
    stem_parts = [p for p in re.split(r"[-_]+", stem) if p]
    if len(stem_parts) > 1 and stem.islower():
        return "".join(p[0].upper() + p[1:] for p in stem_parts) + ".txt"
    if stem and stem[0].islower():
        stem = stem[0].upper() + stem[1:]
    return f"{stem}.txt"


def _pick_preferred_bundle(paths, app_name=""):
    """Pick preferred path matching <AppName>, then any paste/ path, else first path.

    Args:
        paths: non-empty sequence of relative script paths.
        app_name: canonical application display name.

    Returns:
        Normalized `<AppName>.txt` filename from the highest-priority path.
    """
    clean_app = re.sub(r"[^A-Za-z0-9]", "", app_name).lower()
    if clean_app:
        for path in paths:
            if _normalize_bundle_filename(path, app_name).lower() == f"{clean_app}.txt":
                return _normalize_bundle_filename(path, app_name)
    for path in paths:
        cleaned = re.sub(r"^(?:\./)+", "", path).lstrip("/")
        if re.match(r"^(?:scripts/gov/)?paste/", cleaned, re.I) or "/paste/" in cleaned.lower():
            return _normalize_bundle_filename(path, app_name)
    return _normalize_bundle_filename(paths[0], app_name)


def resolve_bundle_name(manifest_data, readme_text, app_name=""):
    """Resolve canonical Teams Files bundle filename (<AppName>.txt) or '' if none.

    Args:
        manifest_data: parsed paste_bundles.json dictionary or None.
        readme_text: raw README.md content for fallback scan.
        app_name: canonical application display name.

    Returns:
        Normalized `<AppName>.txt` filename string, or empty string if absent.
    """
    if isinstance(manifest_data, dict):
        outs = [
            str(b.get("out", "")).replace("\\", "/").strip()
            for b in (manifest_data.get("bundles") or [])
            if isinstance(b, dict) and b.get("out")
        ]
        if outs:
            return _pick_preferred_bundle(outs, app_name)
    matches = [m.group(2).strip().replace("\\", "/") for m in TXT_LINK_RE.finditer(readme_text)]
    if matches:
        return _pick_preferred_bundle(matches, app_name)
    return ""


def extract_support_note(readme_text):
    """Return normalized Rhope-Ops support guidance."""
    match = SUPPORT_QUOTE_RE.search(readme_text)
    if match and "rhope-ops" in match.group(1).lower():
        text = re.sub(r"^Have concerns\?\s*", "", match.group(1).strip())
        return text[0].upper() + text[1:] if text else DEFAULT_SUPPORT
    return DEFAULT_SUPPORT


def build_header_meta(version, authority):
    """Build single-line header metadata without internal engine or kit version tags."""
    if authority and authority != DEFAULT_AUTHORITY:
        return f"**Version:** `{version}` · **Authority:** {authority}"
    return f"**Version:** `{version}`"


def build_requirements(bundle_name, app_name=""):
    """Build plain-English Before You Start requirements list.

    Args:
        bundle_name: resolved Teams Files bundle filename or empty string.
        app_name: the app name for the execution-policy line.

    Returns:
        Markdown bullet list string of end-user workstation requirements.
    """
    if bundle_name:
        return "\n".join([
            "- Windows PowerShell ISE (built-in on your work computer)",
            "- CAC sign-in for DoD365 SharePoint or Teams",
            "- You do not need admin rights.",
            "- %s does not change the execution policy." % (app_name or "The app"),
        ])
    return "\n".join([
        "- Standard DoD365 or workstation access",
        "- You do not need admin rights.",
    ])


def build_quick_start(bundle_name):
    """Build 4-step ASD-STE100 Teams Files + Windows PowerShell ISE install steps.

    Args:
        bundle_name: resolved Teams Files bundle filename or empty string.

    Returns:
        Numbered Markdown install steps for the How to Install section.
    """
    if bundle_name:
        return "\n".join([
            f"1. In Teams, open **Files** > `Anax/bundles/{bundle_name}`, press `Ctrl+A`, then press `Ctrl+C`.",
            "2. Open **Windows PowerShell ISE** on your work computer. Do not click **Run as administrator**.",
            "3. In **Windows PowerShell ISE**, press `Ctrl+N`, press `Ctrl+V`, then press `F5`.",
            "4. Follow the steps in the **Anax** window.",
        ])
    return "\n".join([
        "1. Ask your team owner for the package in the Teams **Files** tab.",
        "2. Follow the setup prompts on your work computer.",
    ])


def _format_inline_html(text):
    """Escape HTML and convert **bold** and `code` spans for Teams Announcement rich paste."""
    escaped = html_lib.escape(text, quote=False)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def render_teams_html(markdown_text):
    """Convert rendered TEAMS_CARD Markdown into clean semantic HTML for Teams announcement paste.

    Args:
        markdown_text: rendered Markdown string from render_teams_card().

    Returns:
        Semantic HTML fragment without raw Markdown tokens or tables.
    """
    out, list_tag = [], ""
    # Close an open ul or ol element before switching Markdown block types.
    def _close_list():
        if list_tag:
            out.append(f"</{list_tag}>")
        return ""
    for raw in markdown_text.splitlines():
        line = raw.strip()
        if not line:
            list_tag = _close_list()
            continue
        if line.startswith("# "):
            list_tag = _close_list()
            out.append(f"<h2>{_format_inline_html(line[2:].strip())}</h2>")
        elif line.startswith("## "):
            list_tag = _close_list()
            out.append(f"<h3>{_format_inline_html(line[3:].strip())}</h3>")
        elif IMG_MD_RE.fullmatch(line):
            list_tag = _close_list()
            img_m = IMG_MD_RE.fullmatch(line)
            alt_attr = html_lib.escape(img_m.group(1).strip(), quote=True)
            src_attr = html_lib.escape(img_m.group(2).strip(), quote=True)
            out.append(f'<figure><img src="{src_attr}" alt="{alt_attr}"></figure>')
        elif line.startswith("- "):
            if list_tag != "ul":
                list_tag = _close_list()
                out.append("<ul>")
                list_tag = "ul"
            out.append(f"  <li>{_format_inline_html(line[2:].strip())}</li>")
        elif re.match(r"^\d+\.\s+", line):
            if list_tag != "ol":
                list_tag = _close_list()
                out.append("<ol>")
                list_tag = "ol"
            item = re.sub(r"^\d+\.\s+", "", line)
            out.append(f"  <li>{_format_inline_html(item)}</li>")
        else:
            list_tag = _close_list()
            out.append(f"<p>{_format_inline_html(line)}</p>")
    _close_list()
    return "\n".join(out) + "\n"


PAGE_STYLE = """:root{color-scheme:light}
body{margin:0;background:#F2F5F9;color:#14243B;font:16px/1.5 "Segoe UI",Inter,sans-serif}
.band{background:#0B2545;color:#FFFFFF;border-bottom:3px solid #FFCD00;padding:16px 24px;font-weight:600;font-size:20px}
.wrap{max-width:760px;margin:0 auto;padding:24px}
.how{user-select:none;-webkit-user-select:none}
.how h1{font-size:24px;margin:0 0 8px}
.how button{font:600 16px "Segoe UI",Inter,sans-serif;color:#FFFFFF;background:#00539F;border:0;border-radius:6px;padding:10px 20px;cursor:pointer}
.how button:focus-visible{outline:3px solid #00308F;outline-offset:2px}
.how .state{margin-left:12px;color:#1E7344;font-weight:600}
#card{background:#FFFFFF;border:1px solid #7B8899;border-radius:8px;padding:24px;margin-top:24px}
#card img{max-width:100%;height:auto}
#card figure{margin:16px 0 8px}"""

# Turns the SVG banner into a PNG when the page opens (Teams takes PNG pictures), then copies the card alone.
PAGE_SCRIPT = """const banner=document.getElementById('banner');
function toPng(){const c=document.createElement('canvas');c.width=2560;c.height=640;
c.getContext('2d').drawImage(banner,0,0,2560,640);banner.src=c.toDataURL('image/png');}
if(banner){if(banner.complete){toPng();}else{banner.addEventListener('load',toPng,{once:true});}}
document.getElementById('copy').addEventListener('click',()=>{const r=document.createRange();
r.selectNodeContents(document.getElementById('card'));const s=getSelection();s.removeAllRanges();s.addRange(r);
const ok=document.execCommand('copy');
document.getElementById('state').textContent=ok?'Copied.':'Press Ctrl+C now.';});"""


def _data_uri(path, mime):
    """Return the file as a data address, so that the page needs no other file."""
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def render_teams_page(repo_root, card_markdown):
    """Return one HTML page with the card, its pictures inside, and one button that copies the card.

    Args:
        repo_root: path of the app repo.
        card_markdown: the card from render_teams_card().

    Returns:
        A full HTML page. The steps for the person who posts it are outside the copied part.
    """
    root = Path(repo_root).resolve()
    title = html_lib.escape(card_markdown.splitlines()[0].lstrip("# ").strip())
    body = render_teams_html(card_markdown)

    # Replace a relative picture address by the picture itself.
    def _embed(match):
        return f'src="{_data_uri(root / "docs" / match.group(1), "image/png")}" width="720"'
    body = re.sub(r'src="(assets/previews/[A-Za-z0-9][A-Za-z0-9._-]*\.png)"', _embed, body)
    banner = root / BANNER_REL
    if banner.is_file():
        name = html_lib.escape(card_markdown.splitlines()[0].lstrip("# ").split(" ")[0], quote=True)
        body = f'<p><img id="banner" width="720" alt="{name} banner" src="{_data_uri(banner, "image/svg+xml")}"></p>\n' + body
    return (
        f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{title}: Teams card</title>\n'
        f"<style>\n{PAGE_STYLE}\n</style></head><body>\n<div class=\"band how\">{title}</div>\n<div class=\"wrap\">\n"
        '<div class="how">\n<h1>Post this card in Teams</h1>\n<ol>\n'
        "<li>On this page, click <strong>Copy the card</strong>.</li>\n"
        "<li>In Teams, open the channel, start a new post, then press <code>Ctrl+V</code>.</li>\n"
        "<li>If the post shows no picture, right-click the picture on this page, then click <strong>Copy image</strong>.</li>\n"
        "<li>In the Teams post, click the place for the picture, then press <code>Ctrl+V</code>.</li>\n</ol>\n"
        "<p>Not proved yet in DoD Teams: that the pictures paste together with the text.</p>\n"
        '<button type="button" id="copy">Copy the card</button><span class="state" id="state" role="status"></span>\n</div>\n'
        f'<div id="card">\n{body}</div>\n</div>\n<script>\n{PAGE_SCRIPT}\n</script>\n</body></html>\n'
    )


def render_teams_card(repo_root, template_path=None, support_override=None):
    """Render a DoD Teams Start Here card from a fleet repository.

    Args:
        repo_root: path to the target fleet repository directory.
        template_path: optional override path to TEAMS_CARD.md template.
        support_override: optional custom support contact string.

    Returns:
        Rendered TEAMS_CARD.md Markdown content ending with newline.
    """
    root = Path(repo_root).resolve()
    tpl_file = Path(template_path) if template_path else default_template_path()
    template_text = TEMPLATE_NOTE_RE.sub("", tpl_file.read_text(encoding="utf-8"))

    readme_text = read_text_optional(root / "README.md")
    agents_meta = parse_agents_metadata(read_text_optional(root / "AGENTS.md"))
    manifest_raw = read_text_optional(root / "scripts/paste_bundles.json")
    manifest_data = json.loads(manifest_raw) if manifest_raw.strip() else None

    app_name = extract_app_name(readme_text, manifest_data, root.name)
    bundle_name = resolve_bundle_name(manifest_data, readme_text, app_name=app_name)
    version = read_version(root)
    authority = extract_authority(readme_text, agents_meta["purpose"])

    values = {
        "{{APP_NAME}}": app_name,
        "{{HEADER_META}}": build_header_meta(version, authority),
        "{{PURPOSE}}": extract_purpose(readme_text, agents_meta["purpose"]),
        "{{HIGHLIGHTS}}": extract_highlights(readme_text),
        "{{PREVIEWS}}": build_previews(root, app_name),
        "{{REQUIREMENTS}}": build_requirements(bundle_name, app_name),
        "{{QUICK_START}}": build_quick_start(bundle_name),
        "{{SUPPORT_NOTE}}": (support_override or "").strip() or extract_support_note(readme_text),
    }
    rendered = template_text
    for key, value in values.items():
        rendered = rendered.replace(key, value)
    rendered = re.sub(r"\n{3,}", "\n\n", rendered)
    return rendered.rstrip() + "\n"


def check_or_write(rendered, output_path, check_only):
    """Print, write, or verify the rendered Teams card.

    Args:
        rendered: rendered card Markdown or HTML string.
        output_path: destination Path or None for stdout.
        check_only: True to compare rendered against existing file on disk.

    Returns:
        Exit code 0 on success/match, 1 on mismatch or missing file.
    """
    if check_only:
        if output_path is None or not output_path.is_file():
            print(f"TEAMS CARD FAIL: missing file {output_path}", file=sys.stderr)
            return 1
        current = output_path.read_text(encoding="utf-8")
        if current == rendered:
            print(f"TEAMS CARD PASS: {output_path} is up to date")
            return 0
        diff = difflib.unified_diff(
            current.splitlines(keepends=True), rendered.splitlines(keepends=True),
            fromfile=str(output_path), tofile="expected",
        )
        sys.stderr.writelines(diff)
        print(f"TEAMS CARD FAIL: {output_path} is out of date", file=sys.stderr)
        return 1
    if output_path is None:
        sys.stdout.write(rendered)
        return 0
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    print(f"TEAMS CARD WRITTEN: {output_path}")
    return 0


def build_parser():
    """Create and return the CLI ArgumentParser for build_teams_card.py.

    Returns:
        Configured argparse.ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        description="Render a DoD Teams Start Here card from a fleet repository."
    )
    parser.add_argument("--repo-root", default=".", help="Path to the fleet repository root (default: .)")
    parser.add_argument("--output", default=None, help="Output file path (default: stdout, or docs/TEAMS_CARD.md with --check)")
    parser.add_argument("--check", action="store_true", help="Exit 0 if --output matches rendered card, 1 if missing or stale")
    parser.add_argument("--html", action="store_true", help="Output clean rich HTML for Teams Announcement paste (disables --check)")
    parser.add_argument("--page", action="store_true", help="Output one HTML page that holds the pictures and copies the card for Teams")
    parser.add_argument("--template", default=None, help="Path to TEAMS_CARD.md template (default: kit docs/templates/TEAMS_CARD.md)")
    parser.add_argument("--support", default=None, help="Override support note text")
    parser.add_argument("--test", action="store_true", help="Run unit tests in scripts/build_teams_card_test.py")
    return parser


def main(argv=None):
    """Run the CLI workflow for build_teams_card.py.

    Args:
        argv: optional list of command-line arguments overriding sys.argv.

    Returns:
        Exit status integer (0 on pass, non-zero on failure).
    """
    args = build_parser().parse_args(argv)
    if args.test:
        test_file = Path(__file__).resolve().parent / "build_teams_card_test.py"
        if not test_file.is_file():
            print("TEAMS CARD TEST SKIP: build_teams_card_test.py is kit-only")
            return 0
        return subprocess.run([sys.executable, str(test_file)], check=False).returncode
    repo_root = Path(args.repo_root).resolve()
    problems = preview_problems(repo_root)
    if problems:
        print("TEAMS CARD FAIL: " + "; ".join(problems), file=sys.stderr)
        return 1
    rendered = render_teams_card(repo_root=repo_root, template_path=args.template, support_override=args.support)
    if args.page:
        rendered = render_teams_page(repo_root, rendered)
        size = len(rendered.encode("utf-8"))
        if size > MAX_PAGE_BYTES:
            print(f"TEAMS CARD FAIL: the page has {size} bytes; the limit is {MAX_PAGE_BYTES}. Use a smaller picture.", file=sys.stderr)
            return 1
    elif args.html:
        if args.check:
            print("TEAMS CARD FAIL: --html cannot be combined with --check", file=sys.stderr)
            return 2
        rendered = render_teams_html(rendered)
    output_path = Path(args.output) if args.output else ((repo_root / DEFAULT_OUTPUT_REL) if args.check else None)
    return check_or_write(rendered, output_path, args.check)


if __name__ == "__main__":
    sys.exit(main())
