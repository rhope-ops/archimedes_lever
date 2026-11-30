#!/usr/bin/env bash
# Antigravity session setup (GEMINI.md "Hooks and guardrails"; the Administrator's plan of 2026-11-30, step 4).
# Prevents: an Antigravity session that misses the repo skills or a check tool, or pushes with no name list.
# Network: the package registries (pip, Go proxy) only when a check tool is missing.
# Writes: a copy of .claude/skills in .agents/skills (kept out of git in info/exclude of the common git dir); missing check tools.
# Credentials: none. It never prints the name list: check_content.py --status reads it and shows only a count and a fingerprint.
# Run it at session start from the repo root: bash scripts/ag_setup.sh. It is idempotent.
set -u
top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "ag_setup: run it inside a repo (no git work tree here)"; exit 1; }
cd "$top" || exit 1

# 1. Repo skills as Antigravity workspace skills (Antigravity reads .agents/skills/<name>/SKILL.md). A copy, not a link:
# Antigravity skips symlinked skill folders without a warning (reports of 2026; the Administrator's test, 2026-11-30).
# It deletes only what it made: a symlink of the earlier version, or a copy with its marker file; never through a linked .agents.
mark=.agents/skills/.ag_setup_copy
if [ -L .agents ]; then
  echo "ag_setup: WARN .agents is a symlink; skills not copied"
elif [ -e .agents/skills ] && [ ! -L .agents/skills ] && [ ! -f "$mark" ]; then
  echo "ag_setup: WARN .agents/skills exists and was not made by this script; skills not copied"
elif [ -d .claude/skills ]; then
  mkdir -p .agents && rm -rf .agents/skills && cp -R .claude/skills .agents/skills && : > "$mark"
  ex=$(git rev-parse --git-path info/exclude 2>/dev/null)  # also right in a linked worktree (.git is a file there)
  [ -n "$ex" ] && mkdir -p "$(dirname "$ex")" && touch "$ex" && { grep -qx '/.agents/' "$ex" || printf '/.agents/\n' >> "$ex"; }
  echo "ag_setup: skills copied (.claude/skills -> .agents/skills; run again after a skill changes)"
fi

# 2. Check tools the full lane runs (the same pins as the kit's cloud setup).
command -v bandit >/dev/null && command -v pylint >/dev/null && command -v shellcheck >/dev/null && command -v ruff >/dev/null \
  || pip install -q bandit==1.9.4 ruff==0.17.6 pylint==4.1.4 shellcheck-py==0.9.0.6 || echo "ag_setup: WARN pip install failed"
command -v gitleaks >/dev/null || GOBIN="${HOME}/.local/bin" go install github.com/zricethezav/gitleaks/v8@v8.30.1 \
  || echo "ag_setup: WARN gitleaks install failed"

# 3. The name list: a file only (never printed). The agent copies it from the Administrator's Drive (GEMINI.md).
# The content check's own reader decides (a file of only comments is no list); its output shows only a count and a fingerprint.
if python3 scripts/check_content.py --status 2>/dev/null | grep -q '^denylist: [0-9]'; then
  echo "ag_setup: name list present"
else
  echo "ag_setup: NAME LIST MISSING: copy the agents' name-list file from the Administrator's Google Drive"
  echo "  to ~/.config/pii-guard/denylist.txt (do not print it); until then a push is blocked"
  echo "  (it only warns in a repo whose .check says denylist: warn)"
fi
