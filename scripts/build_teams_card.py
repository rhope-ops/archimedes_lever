#!/usr/bin/env python3
"""Render a Microsoft Teams pinned post or SharePoint Start Here card from a fleet repo.

Reads a fleet repository's README.md, VERSION (or KIT_VERSION), ANAX_LOCK, .check, and AGENTS.md
metadata, then fills docs/templates/TEAMS_CARD.md with the Standard Q4 6-section Start Here layout
(Purpose, Requirements, 4-step Quick Start, Teams/GitHub Links, unified Rhope-Ops Support, Data Boundary).

Input:  --repo-root DIR (default "."), optional --template, --repo-url, --support, --private/--public.
Output: rendered Markdown on stdout, written to --output FILE, or verified with --check
        (exit 0 when up to date, exit 1 when missing or stale).
Run:    python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md
Check:  python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md --check
Test:   python3 scripts/build_teams_card.py --test
Standard library only.
Prevents: stale Teams Start Here cards, broken raw.githubusercontent.com 404 links on private repos,
or drifting Quick Start and Support text across fleet repos.
Network: none.
Writes: --output file only when --output is given without --check.
Credentials: none.
"""

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_TEMPLATE_REL = Path("docs/templates/TEAMS_CARD.md")
DEFAULT_OUTPUT_REL = Path("docs/TEAMS_CARD.md")
DEFAULT_SUPPORT = "Have concerns? Ask in the Teams channel **Rhope-Ops**."
DEFAULT_PURPOSE = "See the repository README for the full description."
DEFAULT_AUTHORITY = "DoD365 Standard Connectors"
GITHUB_WEB_BASE = "https://github.com"
GITHUB_RAW_BASE = "https://raw.githubusercontent.com"

SITE_INTRO_RE = re.compile(r"<!--\s*site:intro\s*-->(.*?)<!--\s*/site:intro\s*-->", re.DOTALL)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>]+>")
HEADING_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
TXT_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+\.txt)\)")
AGENTS_REPO_RE = re.compile(r"^-\s*Repo:\s*(\S+)\s*$", re.MULTILINE)
AGENTS_PURPOSE_RE = re.compile(r"^-\s*Purpose:\s*(.+?)\s*$", re.MULTILINE)
SUPPORT_QUOTE_RE = re.compile(r"^>\s*((?:Have concerns\?|Need help).+?)\s*$", re.MULTILINE)
TEMPLATE_NOTE_RE = re.compile(r"^>\s*Template:.*(?:\r?\n){1,2}", re.MULTILINE)
EXTERNAL_URL_RE = re.compile(r"^https?://", re.IGNORECASE)
ENGINE_VER_RE = re.compile(r"\b(engine-v\d+)\b", re.IGNORECASE)
AUTHORITY_RE = re.compile(r"\b((?:DAFMAN|DAFI|DAFH|AFI|AFMAN|ANGMAN)\s+\d{2}-\d{3,4}(?:\s*\([^)]+\))?)\b")
RELATIVE_CHECK_RE = re.compile(r"^\s*readme-scripts\s*:\s*\d+\s+relative\b", re.MULTILINE | re.IGNORECASE)


def default_template_path():
    """Return the kit's default TEAMS_CARD.md template path."""
    return Path(__file__).resolve().parent.parent / DEFAULT_TEMPLATE_REL


def read_text_optional(path):
    """Read UTF-8 text from path, or return an empty string if the file does not exist."""
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def parse_agents_metadata(agents_text):
    """Extract Repo and Purpose fields from AGENTS.md header lines.

    Args:
        agents_text: full text of AGENTS.md (may be empty).
    Returns:
        A dict with keys "repo" and "purpose" (empty strings when absent or placeholders).
    """
    repo_match = AGENTS_REPO_RE.search(agents_text)
    purpose_match = AGENTS_PURPOSE_RE.search(agents_text)
    repo = repo_match.group(1).strip() if repo_match else ""
    purpose = purpose_match.group(1).strip() if purpose_match else ""
    if "{{" in repo:
        repo = ""
    if "{{" in purpose:
        purpose = ""
    return {"repo": repo, "purpose": purpose}


def read_version(repo_root):
    """Read the version string from VERSION or KIT_VERSION in repo_root."""
    for name in ("VERSION", "KIT_VERSION"):
        text = read_text_optional(repo_root / name).strip()
        if text:
            return text.splitlines()[0].strip()
    return "unreleased"


def read_engine(repo_root, readme_text):
    """Read the Anax engine release string from ANAX_LOCK or README.md.

    Args:
        repo_root: Path to the repository root directory.
        readme_text: full text of README.md.

    Returns:
        Engine release string (for example 'engine-v72') or 'n/a'.
    """
    lock_path = repo_root / "ANAX_LOCK"
    if lock_path.is_file():
        raw = read_text_optional(lock_path).strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict):
            val = str(data.get("release") or data.get("tag") or data.get("engine") or "").strip()
            if val:
                return val
        m = ENGINE_VER_RE.search(raw)
        if m:
            return m.group(1)
    match = ENGINE_VER_RE.search(readme_text)
    return match.group(1) if match else "n/a"


def extract_authority(readme_text, agents_purpose=""):
    """Extract the governing DAF/AFI authority from README.md or AGENTS.md."""
    for text in (readme_text, agents_purpose):
        match = AUTHORITY_RE.search(text)
        if match:
            return match.group(1)
    return DEFAULT_AUTHORITY


def extract_app_name(readme_text, fallback_name):
    """Return the first top-level Markdown heading from README.md, or fallback_name."""
    match = HEADING_RE.search(readme_text)
    if not match:
        return fallback_name
    cleaned = HTML_TAG_RE.sub("", match.group(1)).strip()
    return cleaned or fallback_name


def _clean_prose(text):
    """Strip HTML comments, HTML tags, and collapse whitespace into clean prose."""
    no_comments = HTML_COMMENT_RE.sub("", text)
    no_tags = HTML_TAG_RE.sub("", no_comments)
    lines = [line.strip() for line in no_tags.splitlines() if line.strip()]
    return " ".join(lines).strip()


def _is_skippable_intro_line(stripped):
    """Return True for Markdown lines that are not body prose (badges, rules, headings, quotes)."""
    if stripped.startswith(("![", "---", "***", "___", "#", ">", "|", "<table", "<tr", "</table")):
        return True
    if stripped.startswith("<p><b>") and stripped.endswith("</b></p>"):
        return True
    if stripped.startswith("**") and stripped.endswith("**") and len(stripped) < 80:
        return True
    return False


def extract_purpose(readme_text, agents_purpose=""):
    """Extract the application purpose from README.md, falling back to AGENTS.md.

    Args:
        readme_text: full text of README.md.
        agents_purpose: optional Purpose value parsed from AGENTS.md.

    Returns:
        Single plain-text purpose paragraph.
    """
    intro_match = SITE_INTRO_RE.search(readme_text)
    if intro_match:
        intro = _clean_prose(intro_match.group(1))
        if intro:
            return intro
    body = HTML_COMMENT_RE.sub("", readme_text)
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
    return extracted or agents_purpose or DEFAULT_PURPOSE


def extract_paste_link(readme_text, app_slug=""):
    """Return (label, href) preferring bookmarkable paste/<app_slug>.txt over legacy scripts.

    Args:
        readme_text: full text of README.md.
        app_slug: lowercase repository/app slug used to prefer paste/<slug>.txt.

    Returns:
        Tuple (label, href) for the preferred .txt link, or None if absent.
    """
    matches = list(TXT_LINK_RE.finditer(readme_text))
    if not matches:
        return None
    slug = app_slug.lower()
    if slug:
        preferred = f"paste/{slug}.txt"
        for m in matches:
            href = m.group(2).strip()
            if href.lower().endswith(preferred):
                label = m.group(1).replace("**", "").strip()
                return (label or f"paste/{slug}.txt", href)
    first = matches[0]
    label = first.group(1).replace("**", "").strip()
    return (label or "Open the script", first.group(2).strip())


def detect_is_private(repo_root, paste_info, visibility_override=None):
    """Return True when the repo should use GitHub blob links instead of raw.githubusercontent.com.

    Args:
        repo_root: Path to the repository root directory.
        paste_info: tuple (label, href) from extract_paste_link, or None.
        visibility_override: optional 'private' or 'public' CLI override.

    Returns:
        True when GitHub blob links should be emitted, False for raw links.
    """
    if visibility_override == "private":
        return True
    if visibility_override == "public":
        return False
    check_text = read_text_optional(repo_root / ".check")
    if RELATIVE_CHECK_RE.search(check_text):
        return True
    if paste_info is not None:
        _, href = paste_info
        if "github.com/" in href and "/blob/" in href:
            return True
    return False


def extract_support_note(readme_text):
    """Return unified Rhope-Ops Teams channel support note when README lacks a Rhope-Ops quote."""
    match = SUPPORT_QUOTE_RE.search(readme_text)
    if match and "rhope-ops" in match.group(1).lower():
        return match.group(1).strip()
    return DEFAULT_SUPPORT


GITHUB_RAW_URL_RE = re.compile(r"^https?://raw\.githubusercontent\.com/([^/]+/[^/]+)/([^/]+)/(.+)$", re.I)
GITHUB_BLOB_URL_RE = re.compile(r"^https?://github\.com/([^/]+/[^/]+)/blob/([^/]+)/(.+)$", re.I)
GITHUB_REPO_URL_RE = re.compile(r"^https?://github\.com/([^/]+/[^/]+?)(?:\.git)?/?$", re.I)


def resolve_script_link(href, repo_slug, is_private):
    """Convert a repo-relative or GitHub .txt URL into a GitHub blob URL (private) or raw URL (public).

    Args:
        href: raw link path or full GitHub URL extracted from README.md.
        repo_slug: GitHub 'owner/repo' string, or empty string.
        is_private: True to emit a GitHub blob URL, False to emit a raw.githubusercontent.com URL.

    Returns:
        Resolved URL string or cleaned relative path when repo_slug is absent.
    """
    if EXTERNAL_URL_RE.match(href):
        raw_m = GITHUB_RAW_URL_RE.match(href)
        if raw_m and is_private:
            return f"{GITHUB_WEB_BASE}/{raw_m.group(1)}/blob/{raw_m.group(2)}/{raw_m.group(3)}"
        blob_m = GITHUB_BLOB_URL_RE.match(href)
        if blob_m and not is_private:
            return f"{GITHUB_RAW_BASE}/{blob_m.group(1)}/{blob_m.group(2)}/{blob_m.group(3)}"
        return href
    cleaned = href
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    cleaned = cleaned.lstrip("/")
    if repo_slug and "/" in repo_slug:
        if is_private:
            return f"{GITHUB_WEB_BASE}/{repo_slug}/blob/main/{cleaned}"
        return f"{GITHUB_RAW_BASE}/{repo_slug}/main/{cleaned}"
    return cleaned


def build_requirements(paste_info):
    """Build standard bulleted Requirements lines for a fleet app or repository.

    Args:
        paste_info: tuple (label, href) when README links a .txt bundle, else None.

    Returns:
        Multi-line Markdown bullet list string.
    """
    if paste_info is not None:
        return "\n".join([
            "- Windows PowerShell ISE (built-in)",
            "- CAC sign-in for DoD365 SharePoint or Teams",
            "- No admin rights",
            "- No execution-policy change",
        ])
    return "\n".join([
        "- Git and Python 3.10+",
        "- No admin rights",
    ])


def build_quick_start(paste_info, has_go_md):
    """Build 4-step ASD-STE100 Quick Start aligned with Teams Files and PowerShell ISE.

    Args:
        paste_info: tuple (label, href) when README links a .txt bundle, else None.
        has_go_md: True when the repository has a top-level go.md guide.

    Returns:
        Multi-line Markdown numbered list string.
    """
    if paste_info is not None:
        _, href = paste_info
        bundle_name = Path(href).name
        steps = [
            f"1. In Teams, open **Files** > `Anax/bundles/{bundle_name}`, press `Ctrl+A`, then press `Ctrl+C`.",
            "2. Open **Windows PowerShell ISE** on your work computer (do not click **Run as administrator**).",
            "3. In **Windows PowerShell ISE**, press `Ctrl+N`, press `Ctrl+V`, then press `F5`.",
            "4. Follow the steps in the **Anax** window.",
        ]
        if has_go_md:
            steps.append("5. For the test round steps, open `go.md` in the repository.")
        return "\n".join(steps)
    return "\n".join([
        "1. Open the repository page in a browser.",
        "2. Run the setup and check commands listed in `README.md`.",
    ])


def build_links_block(paste_info, repo_slug, repo_url, has_go_md, is_private):
    """Build the Markdown bullet list of Teams and GitHub Links for the Teams card.

    Args:
        paste_info: tuple (label, href) for the .txt bundle, or None.
        repo_slug: GitHub 'owner/repo' string, or empty string.
        repo_url: repository web URL, or empty string.
        has_go_md: True when the repository has a top-level go.md file.
        is_private: True to emit GitHub blob/main/ URL instead of raw.githubusercontent.com.

    Returns:
        Multi-line Markdown bullet list string.
    """
    lines = []
    if paste_info is not None:
        label, href = paste_info
        bundle_name = Path(href).name
        script_url = resolve_script_link(href, repo_slug, is_private)
        kind_note = "open in GitHub, click **Raw**" if is_private else "raw link"
        lines.append(f"- **Teams bundle (primary on NIPR):** `Files > Anax/bundles/{bundle_name}`")
        lines.append(f"- **Script (`.txt`, {kind_note}):** [{label}]({script_url})")
    if repo_url:
        lines.append(f"- **Repository README:** {repo_url}")
        if has_go_md:
            lines.append(f"- **Test round guide:** {repo_url.rstrip('/')}/blob/main/go.md")
    elif has_go_md:
        lines.append("- **Test round guide:** `go.md`")
    if not lines:
        lines.append("- **Repository README:** `README.md`")
    return "\n".join(lines)


def render_teams_card(repo_root, template_path=None, repo_url=None, support_override=None, visibility=None):
    """Render a ready-to-paste Standard Q4 Teams card from a fleet repository.

    Args:
        repo_root: Path to the target fleet repository.
        template_path: optional Path to a custom TEAMS_CARD.md template.
        repo_url: optional repository web URL override.
        support_override: optional support note override.
        visibility: optional 'private' or 'public' override.
    Returns:
        Rendered Markdown text ending with a single newline.
    """
    root = Path(repo_root).resolve()
    tpl_file = Path(template_path) if template_path else default_template_path()
    template_text = TEMPLATE_NOTE_RE.sub("", tpl_file.read_text(encoding="utf-8"))

    readme_text = read_text_optional(root / "README.md")
    agents_meta = parse_agents_metadata(read_text_optional(root / "AGENTS.md"))
    repo_slug = agents_meta["repo"]
    explicit_url = (repo_url or "").strip()
    if explicit_url:
        slug_m = GITHUB_REPO_URL_RE.match(explicit_url)
        if slug_m:
            repo_slug = slug_m.group(1)
    resolved_url = explicit_url.removesuffix(".git") if explicit_url else (f"{GITHUB_WEB_BASE}/{repo_slug}" if repo_slug else "")
    app_slug = repo_slug.split("/")[-1] if "/" in repo_slug else root.name
    has_go_md = (root / "go.md").is_file()
    paste_info = extract_paste_link(readme_text, app_slug=app_slug)
    is_private = detect_is_private(root, paste_info, visibility_override=visibility)

    values = {
        "{{APP_NAME}}": extract_app_name(readme_text, root.name),
        "{{VERSION}}": read_version(root),
        "{{ENGINE}}": read_engine(root, readme_text),
        "{{AUTHORITY}}": extract_authority(readme_text, agents_meta["purpose"]),
        "{{PURPOSE}}": extract_purpose(readme_text, agents_meta["purpose"]),
        "{{REQUIREMENTS}}": build_requirements(paste_info),
        "{{QUICK_START}}": build_quick_start(paste_info, has_go_md),
        "{{LINKS}}": build_links_block(paste_info, repo_slug, resolved_url, has_go_md, is_private),
        "{{SUPPORT_NOTE}}": (support_override or "").strip() or extract_support_note(readme_text),
    }
    rendered = template_text
    for key, value in values.items():
        rendered = rendered.replace(key, value)
    return rendered.rstrip() + "\n"


def check_or_write(rendered, output_path, check_only):
    """Print, write, or verify the rendered Teams card.

    Args:
        rendered: rendered Markdown string.
        output_path: target Path to write or check, or None for stdout.
        check_only: True to compare output_path against rendered without writing.

    Returns:
        Exit code 0 on match/write, 1 when --check finds a missing or stale file.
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
            current.splitlines(keepends=True),
            rendered.splitlines(keepends=True),
            fromfile=str(output_path),
            tofile="expected",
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
    """Create the CLI argument parser for build_teams_card.py.

    Returns:
        Configured argparse.ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        description="Render a Microsoft Teams pinned post / SharePoint Start Here card from a fleet repo."
    )
    parser.add_argument("--repo-root", default=".", help="Path to the fleet repository root (default: .)")
    parser.add_argument("--output", default=None, help="Output Markdown file path (default: stdout, or docs/TEAMS_CARD.md with --check)")
    parser.add_argument("--check", action="store_true", help="Exit 0 if --output matches rendered card, 1 if missing or stale")
    parser.add_argument("--template", default=None, help="Path to TEAMS_CARD.md template (default: kit docs/templates/TEAMS_CARD.md)")
    parser.add_argument("--repo-url", default=None, help="Override repository web URL")
    parser.add_argument("--support", default=None, help="Override support note text")
    vis = parser.add_mutually_exclusive_group()
    vis.add_argument("--private", action="store_true", help="Force GitHub blob link for private repositories")
    vis.add_argument("--public", action="store_true", help="Force raw.githubusercontent.com link for public repositories")
    parser.add_argument("--test", action="store_true", help="Run unit tests in scripts/build_teams_card_test.py")
    return parser


def main(argv=None):
    """CLI entry point for build_teams_card.py.

    Args:
        argv: optional list of CLI argument strings (defaults to sys.argv[1:]).

    Returns:
        Process exit code (0 on success, 1 on check failure).
    """
    args = build_parser().parse_args(argv)
    if args.test:
        test_file = Path(__file__).resolve().parent / "build_teams_card_test.py"
        if not test_file.is_file():
            print("TEAMS CARD TEST SKIP: build_teams_card_test.py is kit-only")
            return 0
        return subprocess.run([sys.executable, str(test_file)], check=False).returncode
    repo_root = Path(args.repo_root).resolve()
    visibility = "private" if args.private else ("public" if args.public else None)
    rendered = render_teams_card(
        repo_root=repo_root,
        template_path=args.template,
        repo_url=args.repo_url,
        support_override=args.support,
        visibility=visibility,
    )
    if args.output:
        output_path = Path(args.output)
    elif args.check:
        output_path = repo_root / DEFAULT_OUTPUT_REL
    else:
        output_path = None
    return check_or_write(rendered, output_path, args.check)


if __name__ == "__main__":
    sys.exit(main())
