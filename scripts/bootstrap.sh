#!/usr/bin/env bash
# Fill the template placeholders in a new project made from the kit (kit.config.json "kit_repo").
# Prevents: a new project keeps template placeholders, the wrong owner word or tier files, or the kit-only files, so it runs with unset values
# Usage: scripts/bootstrap.sh "Project Name" Owner/repo "One-line purpose" ["Owner name"] ["Time zone"] [starter|full]
# Owner name: what agents call the decider (default "the Administrator"). A private repo may use your name; a public repo uses a role,
# for example "the administrator".
# Time zone: an IANA name for project log times, for example Europe/Berlin or America/New_York (default UTC).
# Tier (default starter): starter keeps the core rules, hooks and checks, and the name denylist only warns when missing;
# full adds orchestration, the project log, the bloat audit and the rule tests (scripts/sync_baseline.py ADVANCED_FILES).
# KIT_COMMIT (optional environment variable): the kit commit for .check.lock; default the branch kit-main, else unknown.
# The script deletes itself when it finishes. Review the result, then commit and push.
# Network: none.
# Writes: the files of this repo: it fills the placeholders, renames the Administrator word, applies the tier, writes README.md,
#   .check.state.json and .check.lock, and deletes the kit-only files and itself.
# Credentials: none.
set -euo pipefail

if [ $# -lt 3 ] || [ $# -gt 6 ]; then
  echo 'usage: scripts/bootstrap.sh "Project Name" Owner/repo "One-line purpose" ["Owner name"] ["Time zone"] [starter|full]' >&2
  exit 1
fi

owner_re='^[A-Za-z0-9 ._,()-]+$'
if [ $# -ge 4 ] && ! [[ "$4" =~ $owner_re ]]; then
  echo 'error: owner name: use letters, digits, space . _ , ( ) - only' >&2
  exit 1
fi

BS_TIER="${6:-starter}"
case "$BS_TIER" in starter|full) ;; *) echo "error: tier '$BS_TIER': use starter or full" >&2; exit 1 ;; esac

BS_TZ="${5:-UTC}"
if ! [[ "$BS_TZ" =~ ^[A-Za-z0-9_+/-]+$ ]] || { [ "$BS_TZ" != UTC ] && ! python3 -c 'import sys, zoneinfo; zoneinfo.ZoneInfo(sys.argv[1])' "$BS_TZ" 2>/dev/null; }; then
  echo "error: time zone '$BS_TZ' is not a known IANA name (for example UTC, Europe/Berlin, America/New_York)" >&2
  exit 1
fi

cd "$(git rev-parse --show-toplevel)"

# The dod-security line of .check, read before the first write: a typo must stop the run while the tree is unchanged.
if ! python3 -c 'import sys; sys.path.insert(0, "scripts"); from check_settings import dod_security; dod_security(".")' 2>/dev/null; then
  echo "error: the dod-security line of .check is not 'on' or 'off'; correct it and run bootstrap again" >&2
  exit 1
fi
# KIT_COMMIT (optional, for the kit lock below), also checked before the first write.
if [ -n "${KIT_COMMIT:-}" ] && ! git rev-parse --verify -q "$KIT_COMMIT^{commit}" >/dev/null; then
  echo "error: KIT_COMMIT '$KIT_COMMIT' is not a commit in this repo" >&2
  exit 1
fi

export BS_NAME="$1" BS_REPO="$2" BS_PURPOSE="$3" BS_OWNER="${4:-the Administrator}" BS_TZ BS_DATE BS_TIME
# One clock read in the project time zone, so the date and time agree (project log times use it).
BS_STAMP="$(TZ="$BS_TZ" date '+%F %H:%M')"
BS_DATE="${BS_STAMP% *}"
BS_TIME="${BS_STAMP#* }"

# The kit's docs/DECISIONS.md and docs/LOG.md are the administrator's own, public record (2026-11-13): a project starts from
# the blank copies in docs/templates/ instead.
for f in DECISIONS.md LOG.md; do
  if [ -f "docs/templates/$f" ]; then mv -f -- "docs/templates/$f" "docs/$f"; fi
done
rm -rf -- docs/templates

# The kit's own "Project rules" (fleet choices, its central log) are not a new project's rules: keep the heading only (2026-11-30).
python3 -c 'import pathlib, re; p = pathlib.Path("AGENTS.md"); t = p.read_text(encoding="utf-8")
p.write_text(re.sub(r"(?ms)^(## Project rules\n(?:\n<!--[^\n]*-->\n)?).*", r"\1\n- None yet.\n", t), encoding="utf-8")'
files=(AGENTS.md docs/NEXT_PROMPT.md docs/DECISIONS.md docs/host-prompts.md docs/LOG.md)
for f in "${files[@]}"; do
  perl -pi -e 's/\{\{PROJECT_NAME\}\}/$ENV{BS_NAME}/g; s/\{\{REPO\}\}/$ENV{BS_REPO}/g; s/\{\{PURPOSE\}\}/$ENV{BS_PURPOSE}/g;
    s/\{\{SHORT_NAME\}\}/(split " ", $ENV{BS_NAME})[0]/ge; s/\{\{DATE\}\}/$ENV{BS_DATE}/g; s/\{\{TIME\}\}/$ENV{BS_TIME}/g; s/\{\{TIMEZONE\}\}/$ENV{BS_TZ}/g; s/\{\{OWNER\}\}/the Administrator/g;
    $_ = "" if /^> Template: first use fills in/' "$f"
done

# Replace the role word "the Administrator" / "The Administrator".
if [ "$BS_OWNER" != "the Administrator" ]; then
  # The same files sync_baseline.py renames (those of its COPY_FILES that hold the Administrator word), so a sync right after bootstrap changes nothing.
  # Not renamed on purpose: docs/FIRST_USE.md and scripts/first_use_check.py, whose
  # "the Administrator" is an option, a role or a literal the script needs.
  # The list comes from the sync itself (COPY_FILES without NO_OWNER_RENAME), so it cannot fall behind it.
  mapfile -t kit_owner_files < <(python3 -c 'import os, sys; sys.path.insert(0, "scripts"); import sync_baseline as s; print("\n".join(f for f in s.COPY_FILES if f not in s.NO_OWNER_RENAME and os.path.isfile(f)))')
  owner_files=("${files[@]}" "${kit_owner_files[@]}" .check GEMINI.md docs/MAINTAINER_RUNBOOK.md docs/check-config-schema.md docs/github/README.md)  # kit-only text a project keeps
  for f in "${owner_files[@]}"; do
    [ -f "$f" ] && perl -pi -e 'my $c = ucfirst $ENV{BS_OWNER}; s/\b([Tt])he Administrator\b/$1 eq "T" ? $c : $ENV{BS_OWNER}/ge' "$f"
  done
fi

# Tier: AGENTS.md blocks, and in starter the advanced files go (one list: scripts/sync_baseline.py ADVANCED_FILES).
python3 scripts/sync_baseline.py --set-tier "$BS_TIER"
if [ "$BS_TIER" = starter ] && [ -f .check ] && ! grep -qx 'denylist: warn' .check; then
  printf '%s\n' '# Starter tier: a missing name denylist warns instead of blocking. Delete this line to block (full tier default).' 'denylist: warn' >> .check
fi

log_row=""
[ -f docs/LOG.md ] && log_row=$'\n| [docs/LOG.md](docs/LOG.md) | The project log |'
# README layout: .claude/skills/deliver/SKILL.md "Project identity" (7); the social preview card goes on line 1 once it exists.
cat > README.md <<EOF
# $BS_NAME

$BS_PURPOSE

**One line: who it is for.**

One paragraph: what the project does for the person who uses it.

> [!NOTE]
> $BS_NAME is in design. Nothing is built or tested yet.

---

### 🔺 Summary

<table>
<tr><td><b>Boundary:</b></td><td>what data stays where.</td></tr>
<tr><td><b>Access:</b></td><td>which account and rights it uses.</td></tr>
</table>

> Have concerns? Ask $BS_OWNER.

---

### 🔺 How it works

The steps, from start to result.

---

### 🔺 Limitations

| Not done | Why |
|---|---|
| - | - |

---

### 🔺 Safety

- What it never does.

---

### 🔺 Files

| File | What it holds |
|---|---|
| [AGENTS.md](AGENTS.md) | Rules for every agent on this repo |
| [docs/NEXT_PROMPT.md](docs/NEXT_PROMPT.md) | Status and next steps |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisions and their dates |${log_row}
| [docs/WORKING_WITH_AGENTS.md](docs/WORKING_WITH_AGENTS.md) | New to AI agents? Start here |
EOF

present=(); for f in "${files[@]}" README.md; do [ -f "$f" ] && present+=("$f"); done
if ! python3 scripts/check_blocks.py --placeholders "${present[@]}"; then
  echo "error: placeholders remain (listed above)" >&2
  exit 1
fi

# The Administrator's preferences template (PREFERENCES.md), the kit's file list (docs/FILES.md) and its tool list (docs/tools.md) live only in the template repo. The kit's license moves next to the docs: the copied scripts
# stay under it, and the root LICENSE is the project's own choice (docs/FIRST_USE.md, question 6).
rm -rf -- PREFERENCES.md docs/FILES.md docs/tools.md docs/fleet.md docs/changes docs/account-skills docs/assets \
  docs/brand/social-cards.json docs/brand/marks scripts/social_preview.py scripts/marks.py .github/workflows/release.yml
# The kit's own review reports and archive describe the kit, not the project; docs/reviews/README.md stays.
find docs/reviews -mindepth 1 -maxdepth 1 ! -name 'README.md' -exec rm -rf -- {} + 2>/dev/null || true
# The kit's state (.check.state.json: its last audit and time baselines) is the kit's own. The project starts with a
# fresh file: the code standard adopted with no debt (the kit's code meets it), no audit yet and no time baselines.
printf '%s\n' '{' ' "code_standard": {' '  "debt": {}' ' }' '}' > .check.state.json
# Projects do not stay in sync with the kit (the Administrator, 2026-11-13): the sync tools stay in the kit only.
# The token log hook is installed from the kit by the cloud setup scripts (the Administrator, 2026-11-17).
# The kit lock (.check.lock) of the new project. KIT_COMMIT (optional) names the kit commit; else kit-main, else unknown.
python3 scripts/sync_baseline.py --lock-here ${KIT_COMMIT:+--kit-commit "$KIT_COMMIT"}
mapfile -t kit_only < <(python3 -c 'import sys; sys.path.insert(0, "scripts"); import sync_baseline as s; print("\n".join(s.KIT_ONLY_FILES))')
rm -f -- "${kit_only[@]}" scripts/sync_baseline.py scripts/sync_merge.py scripts/drift.py scripts/token_log.py scripts/token_log_test.py \
  scripts/drift_test.py scripts/bootstrap_cli_test.py scripts/check_lock_cli_test.py scripts/drift_cli_test.py \
  scripts/sync_test.py scripts/kit_config.py kit.config.json KIT_VERSION docs/CHANGELOG.md docs/KIT_HANDOFF.md \
  scripts/kit_package.py pyproject.toml  # the kit package (P3): a project installs it, it does not build it
# The kit's threat model describes the kit. The DoD group (sync_baseline.DOD_FILES) stays only with `dod-security: on`
# in .check (fleet v2 DEC 4: opt-in); a project writes its own threat model.
rm -f -- docs/threat-model.md
dod=0
python3 -c 'import sys; sys.path.insert(0, "scripts"); from check_settings import dod_security
try:
    sys.exit(0 if dod_security(".") else 1)
except ValueError as e:
    print(e, file=sys.stderr)
    sys.exit(2)' || dod=$?
case "$dod" in
  0) ;;
  1) rm -f -- SECURITY.md .github/dependabot.yml .github/workflows/security.yml ;;
  *) echo "error: the dod-security line of .check is not 'on' or 'off'; correct it and run bootstrap again" >&2; exit 1 ;;
esac
if [ -f LICENSE ]; then mv -- LICENSE docs/archimedes_lever-LICENSE.txt; fi

rm -- "$0"
if [ "$BS_OWNER" != "the Administrator" ] && [ -f .check ]; then
  echo "Note: the content check is on (.check). If \"$BS_OWNER\" is a real name in your denylist, the check blocks it: remove .check in a private repo."
fi
echo "Done. Next: review with 'git diff', then commit and push."
echo "Then paste the Project text from docs/host-prompts.md into the claude.ai Project instructions."
