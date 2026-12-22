#!/usr/bin/env bash
# Antigravity session setup (.agents/rules/security-and-pii.md; the Administrator's plan of 2026-11-30, step 4).
# Prevents: an Antigravity session that misses the repo skills or a check tool, or pushes with no name list.
# Network: the package registries (pip, Go proxy) only when a check tool is missing.
# Writes: a copy of .claude/skills in .agents/skills (kept out of git in info/exclude of the common git dir); missing check tools.
# Credentials: none. It never prints the name list: check_content.py --status reads it and shows only a count and a fingerprint.
# Run it at session start from the repo root: bash scripts/ag_setup.sh. It is idempotent. The Antigravity SessionStart hook
# runs only the skills copy (--skills-only).
set -u
case "${1:-}" in ''|--skills-only) ;; *) echo "ag_setup: unknown argument '$1' (usage: bash scripts/ag_setup.sh [--skills-only])"; exit 2 ;; esac
top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "ag_setup: run it inside a repo (no git work tree here)"; exit 1; }
cd "$top" || exit 1

# 1. Repo & pinned kit skills as Antigravity workspace skills (.agents/skills/<name>/SKILL.md).
# Copies pinned kit skills from ~/.cache/archimedes-kit/<sha>/ when present (plugin/cached mode, DEC 2a),
# then overlays repo-local .claude/skills/ (including per-repo PROJECT.md overrides and custom skills).
# A copy, not a link: Antigravity skips symlinked skill folders without a warning (2026-11-30).
mark=.agents/skills/.ag_setup_copy
if [ -L .agents ]; then
  echo "ag_setup: WARN .agents is a symlink; skills not copied"
elif [ -e .agents/skills ] && [ ! -L .agents/skills ] && [ ! -f "$mark" ]; then
  echo "ag_setup: WARN .agents/skills exists and was not made by this script; skills not copied"
else
  sha=""
  [ -f .check.lock ] && sha=$(python3 -c 'import json; print(json.load(open(".check.lock")).get("commit",""))' 2>/dev/null || true)
  sha="${sha%$'\r'}"  # Python on Windows ends a line with CR LF
  cdir="${ARCHIMEDES_KIT_CACHE:-${HOME}/.cache/archimedes-kit}/${sha}"
  cached_skills=""
  if [ -n "$sha" ]; then
    [ -d "$cdir/skills" ] && cached_skills="$cdir/skills"
    [ -z "$cached_skills" ] && [ -d "$cdir/.claude/skills" ] && cached_skills="$cdir/.claude/skills"
  fi
  if [ -n "$cached_skills" ] || [ -d .claude/skills ]; then
    mkdir -p .agents && rm -rf .agents/skills && mkdir -p .agents/skills
    [ -n "$cached_skills" ] && cp -R "$cached_skills"/. .agents/skills/
    [ -d .claude/skills ] && cp -R .claude/skills/. .agents/skills/
    : > "$mark"
    ex=$(git rev-parse --git-path info/exclude 2>/dev/null)
    [ -n "$ex" ] && mkdir -p "$(dirname "$ex")" && touch "$ex" && { grep -qx '/.agents/skills/' "$ex" || printf '/.agents/skills/\n' >> "$ex"; }
    echo "ag_setup: skills synced to .agents/skills (cached=${cached_skills:-none}, local=.claude/skills)"
  fi
fi

# --skills-only (the Antigravity SessionStart hook, .agents/hooks.json): step 1 only; no installs, no network.
[ "${1:-}" = "--skills-only" ] && exit 0

# 2. Check tools the full lane runs (pins from toolchain.json when present, else Kit v25.0.0 defaults).
read -r ruff_v sc_v bandit_v gl_v pt_v xd_v < <(python3 -c 'import json, os
p = "toolchain.json"
d = json.load(open(p)) if os.path.isfile(p) else {}
pt = d.get("python_tools", {})
gl = d.get("go_tools", {}).get("gitleaks", {})
print(pt.get("ruff","0.17.6"), pt.get("shellcheck-py","0.9.0.6"), pt.get("bandit","1.9.4"), gl.get("version","8.30.1"),
      pt.get("pytest","9.1.1"), pt.get("pytest-xdist","3.8.0"))')
xd_v="${xd_v%$'\r'}"
command -v bandit >/dev/null && command -v shellcheck >/dev/null && command -v ruff >/dev/null \
  || pip install -q "bandit==$bandit_v" "ruff==$ruff_v" "shellcheck-py==$sc_v" || echo "ag_setup: WARN pip install failed"
# pytest-xdist (kit only: cli_tests needs scripts/sync_test.py): check.sh runs cli_tests in parallel with it.
[ ! -f scripts/sync_test.py ] || python3 -c 'import xdist.plugin' 2>/dev/null \
  || pip install -q "pytest==$pt_v" "pytest-xdist==$xd_v" || echo "ag_setup: WARN pip install failed"
command -v gitleaks >/dev/null || GOBIN="${HOME}/.local/bin" go install "github.com/zricethezav/gitleaks/v8@v$gl_v" \
  || echo "ag_setup: WARN gitleaks install failed"

# 3. The name list: a file only (never printed). The agent copies it from the Administrator's Drive (.agents/rules/security-and-pii.md).
if python3 scripts/check_content.py --status 2>/dev/null | grep -q '^denylist: [0-9]'; then
  echo "ag_setup: name list present"
else
  echo "ag_setup: NAME LIST MISSING: copy the agents' name-list file from the Administrator's Google Drive"
  echo "  to ~/.config/pii-guard/denylist.txt (do not print it); until then a push is blocked"
  echo "  (it only warns in a repo whose .check says denylist: warn)"
fi
