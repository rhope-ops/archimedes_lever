# Caps register

Every numeric cap in the kit, with the defect it stops. A new cap adds a row here in the same pull request (DEC 30, 2026-12-12). A cap with no defect and no outside standard is a removal candidate (DEC 29); a removal is Lane B (AGENTS.md hard rule 8: a higher limit or a removed check is a weaker guard).

As of 2026-12-12 (America/Chicago), kit `main` at c936af4. "Blocks" counts the last 30 days (2026-11-12 to 2026-12-12). Method per row; the kit keeps no log of check outcomes, so a count from commit messages is a floor, not a total.

| # | Cap | Source | Mode | Defect it stops | Who reads the limited thing | Blocks, last 30 days | Outside standard | REC |
|---|---|---|---|---|---|---|---|---|
| 1 | Pull request at most 400 changed lines (label `large-change` to pass) | `scripts/pr_guard.py:41`; `.github/workflows/pr-guard.yml` | block | A diff too large for one fresh review: findings missed | The fresh reviewer and the Administrator | 24 fleet PRs carry `large-change` (kit 2, anax 6, ion 3, archon 9, schima 1, kanon 3) [1] | Code-review studies: defect yield drops past about 200-400 lines per review (SmartBear/Cisco study); Google "small CLs" guide (medium confidence) | Keep |
| 2 | AGENTS.md kit text at most 1,920 tokens; file at most 120 lines and 2,400 tokens | `scripts/check.sh:649-667` | warn (soft list, `check.sh:768`) | Always-loaded instructions that crowd out task context | Every agent, every session | 0 blocks (soft). It is over now: kit ~2,311 tokens [2] | None numeric. Anthropic guidance: keep CLAUDE.md short | Keep as warn; it measures load |
| 3 | Handoff file at most 40 lines | AGENTS.md Default 7 | rule text only (no check) | A handoff that the next session reads in full and rewrites from an old copy | The next session | Not measured (no check) | None | Keep; low cost |
| 4 | Stub at most 220 lines | `scripts/check_fleet_reuse.py:42` | block | A stub that grows into a copy of the engine (fleet reuse) | The fresh reviewer; the fleet | 1 (raised from its earlier limit, the Administrator 2026-12-12: "Raise limit to 220") [3] | None | Keep; it guards Default 2 |
| 5 | SKILL.md over 1,000 words | `scripts/check_instructions.py:510` | warn | A skill too long to load in full; slices miss steps | Every agent that loads the skill | 0 blocks (warn). 8 of 13 kit skills are over [2] | Anthropic skill-authoring guide: keep SKILL.md short, move detail to linked files | Keep as warn |
| 6 | A step at most 60 words, at most 3 actions | `scripts/check_instructions.py:58-59` | block on text people follow | A step a person cannot do right the first time | People on gov devices (round steps, go.md, cards) | Not measured [4] | None for 60 words; 3 actions per step from kit practice (2026-11-21) | Keep |
| 7 | A sentence at most 20 words | `scripts/check_instructions.py:60` | block on text people follow | Long procedure sentences that readers misread | People who follow the steps | Not measured [4] | ASD-STE100 rule 5.1 (procedural sentences: 20 words) (high confidence) | Keep |
| 8 | Content scan: one file at most 2 MB (`content-max-bytes` raises it); a tool call's named files at most 8 MB | `scripts/check_content_scan.py:40`; `scripts/check_content.py:154` | block (fail closed) | A scan that runs past the hook timeout and lets text out unscanned | The content-check hook | 0 found [1] | None numeric; fail-closed design from hard rule 3 | Keep |
| 9 | Agent final reports: 200-300 words (cross-lab-reviewer, implementer, nipr-auditor, ps51-tester, reviewer, scout, verifier) | `.claude/agents/*.md` "Report" lines | rule text only | None recorded | The orchestrator | Not measured | None. Instruction audit 2026-12-12 K5: a word cap cuts evidence the orchestrator needs | Remove (Lane B; agents PR) |
| 10 | Resume prompt at most 100 words | `.claude/skills/handoff/SKILL.md` step 6 | rule text only | A resume prompt that restates the handoff file | The next session | Not measured | None. Audit K5 | Remove (Lane B; agents PR) |

Notes:
1. `gh api -X GET search/issues -f q='repo:rhope-ops/<repo> is:pr label:large-change created:>=2026-11-12'`, 2026-12-12. The label shows a PR passed the cap, not that the cap was wrong.
2. `scripts/check.sh` output on `main`, 2026-12-12.
3. Commit-message search: `git log --since=2026-11-12 -i -F --grep='stub limit' origin/main`.
4. Checks print findings but keep no history; a count needs a log of check outcomes (see GAP in the P4 report).
