# Prompt audit: nomos (own layer)

Scope: snapshot `/tmp/claude-0/s/867911002025/scratchpad/p3/nomos` (main; kit lock 1.7.1, mode cached; frozen). Target: current Claude model. Same method as kanon.md. Nothing was edited or run. AGENTS.md and `.claude/` are guard files: each edit needs the Administrator's request. "after unfreeze" = needs a kit sync first.

Own layer found: AGENTS.md "Commands" and "Project rules", docs/specs/nomos.md (named by a Project rule), scripts/check.local.sh (project test script), tests/. There is no `.claude/skills/*/PROJECT.md` and no project skill or agent (every `.claude/` file except settings.json is in `.check.lock`).

## Word counts

| File | Words | Loaded |
|---|---|---|
| CLAUDE.md | 1 | always |
| AGENTS.md (whole) | 1268 | always |
| AGENTS.md own part (Commands 69 + Project rules 54) | 123 | always |
| docs/specs/nomos.md | 5011 | on demand (Project rule "Spec:" pointer) |

Shouting scan: none in the own part. The own part is lean.

## Findings

| id | file:line | pattern | why it is a problem | proposed fix | conf | sev |
|---|---|---|---|---|---|---|
| N1 | AGENTS.md:5 (Commands, Lint) | false equivalence | Says the PSScriptAnalyzer call is "the same call as scripts/check.local.sh". It is not: check.local.sh:54-67 pins PSScriptAnalyzer 1.23.0, uses PSScriptAnalyzerSettings.psd1 (PS 5.1 syntax, command and type compatibility rules, ParseError) and also scans tests/ps. The AGENTS call uses `-Severity Error,Warning -ExcludeRule PSAvoidUsingWriteHost` on scripts/gov only. An agent that lints by hand gets a pass that the check then fails. Report-true risk. | Point to the check instead of copying a weaker call (diff below). | high | MAJOR |
| N2 | AGENTS.md:3 (Build) | missing precondition | `build_app_html.py` and `build_teams_card.py` are kit scripts the repo does not track (cached mode; check.sh:22-23). The line gives no hint that `scripts/check.sh --kit-install` must run first, so the command fails with "No such file". | Add "(after `scripts/check.sh --kit-install`)". | medium | MINOR |
| N3 | AGENTS.md:4 (Test) | duplicate | The parenthesis lists what check.sh runs; the header of scripts/check.sh already owns that list and will drift. | `Test: scripts/check.sh (full lane) or --fast; what each runs: the header of scripts/check.sh.` | medium | MINOR |
| N4 | docs/specs/nomos.md (18 hits) | stale name | The spec calls the product "SPAR" 18 times and "Nomos" once; AGENTS.md, README and the manifest say Nomos. docs/DECISIONS.md:1 says "Decisions: SPAR". An agent searching for SPAR files finds none. | Rename SPAR to Nomos in the spec and the DECISIONS heading (the Administrator's content change). | medium | MINOR |
| N5 | AGENTS.md:10 (Project rules, Platform) | duplicate | Same platform sentence as kit hard rule 6 and the Purpose line; the three repos nomos, poros, chrysos carry the identical sentence. Only "zero Power Apps" and "self-contained HTML UI" are new. | Optional: shorten to those two facts. No diff. | low | MINOR |
| N6 | AGENTS.md:10 (Spec pointer) | on-demand cost | "Spec: docs/specs/nomos.md" invites a 5,011-word read for any task. | "Spec: docs/specs/nomos.md (read the requirement you work on)". | low | MINOR |
| N7 | scripts/check.local.sh:37-40,72 | env-dependent block | Missing pwsh or PSScriptAnalyzer is SKIP locally but FAIL when `CI` is set. If a cloud session sets `CI`, a container without pwsh fails the whole check. Not a prompt defect; the AGENTS text does not say it (chrysos's does). | Add "SKIP when pwsh or the module is missing, FAIL when CI is set" to Lint (also in diff). | medium | MINOR |

## Network calls in check.local.sh and tests (asked for kanon; checked here too)

- `anax_stub.py build --check` (check.local.sh:24): raw.githubusercontent.com, once per lock, then `.anax-cache` (anax_stub.py:5; the header of check.local.sh says the same). No skip: with no network and no cache it prints "did not finish" and FAILs. Not a gov host.
- `scripts/check.sh --kit-install`: pip install from github.com (cached mode).
- tests/ps/Test-NomosPrereqCheck.ps1 uses `https://usaf.dps.mil/sites/example` only as a string for the uninstall slug match (lines 131-141); header says "Network: none"; the paste's Invoke-AnaxAppUninstall only compares text. I did not trace Invoke-AnaxPrereqCheck (in the paste) beyond its header, which says PSGallery only on user confirmation and the test runs it with `-NoPrompt`. No step skips "off a gov device"; none is meant to run on one.
- Same files and behavior in poros and chrysos.

## Proposed diff (not applied)

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
-- Build: `python3 scripts/build_app_html.py`, `python3 scripts/anax_stub.py build`, and `python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md` (use `--check` to verify HTML/bundles/card).
-- Test: `bash scripts/check.sh` (runs kit checks, `scripts/nipr_guard.py`, `scripts/code_standard.py`, and `scripts/check.local.sh`).
-- Lint: `python3 scripts/code_standard.py` and `pwsh -NoProfile -Command "Invoke-ScriptAnalyzer -Path scripts/gov -ExcludeRule PSAvoidUsingWriteHost -Severity Error,Warning"` (the same call as `scripts/check.local.sh`).
+- Build (run `scripts/check.sh --kit-install` once first): `python3 scripts/build_app_html.py`, `python3 scripts/anax_stub.py build`, and `python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md` (use `--check` to verify HTML/bundles/card).
+- Test: `scripts/check.sh` (full lane) or `--fast`; what each runs: the header of `scripts/check.sh`. Project tests: `scripts/check.local.sh`.
+- Lint: `python3 scripts/code_standard.py`; PSScriptAnalyzer 1.23.0 with `PSScriptAnalyzerSettings.psd1` runs in `scripts/check.local.sh` (SKIP when pwsh or the module is missing, FAIL when `CI` is set).
```

Edits N2, N3, N7 are medium confidence and sit in the same lines as N1; include them only if the Administrator accepts N1. N4 to N6 have no diff. No finding needs a kit sync (nothing marked "after unfreeze").
