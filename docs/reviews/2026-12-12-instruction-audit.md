# Instruction audit against "10 ways you make Claude Code worse" (2026-12-12)

Scope: the Administrator's account preferences, the session plugins, and AGENTS.md of no-more-beyond (NMB), anax and this kit.
Source of the 10 points: Anthropic, "Unhobbling agent harnesses" (claude.dev blog, 2026-12-08; footer "(c) 2026 Anthropic PBC"). Numbers from its toy support-desk benchmark: verification ritual +23 % cost, reviewer on every tool call +89 %, mandatory delegation +55 %, booster +11 %, 6,000-token budget for 12 tickets resolved 41 % of late tickets vs 100 % with 40,000. Correction: the first version of this file called the article unverified.

## Measured load (as of commit heads 2026-12-12)

| Source | Always loaded | On demand |
|---|---|---|
| NMB AGENTS.md | 2,701 words | 17 skills, 15,625 words |
| Anax AGENTS.md | 1,614 words | 13 skills, 20,225 words |
| Kit AGENTS.md | 1,568 words | 13 skills, 22,488 words |
| Account preferences | about 1,750 words (estimate) | - |
| Session skill list | about 110 skill names (account + plugins + repos) | - |
| superpowers plugin | injected at every start: "MUST invoke a skill if 1 % chance" | - |
| Plugin MCP servers | 9 fail to connect every session (proxy 403) | - |

Command: `wc -w AGENTS.md; cat .claude/skills/*/SKILL.md | wc -w` in each clone.

## Findings by point

| # | Point | Where it applies | REC |
|---|---|---|---|
| 1 | Scripting every step | superpowers "invoke skill before ANY response"; preferences: fixed turn-end lines, APPLIED lines, GAP at start of all new work, forced skill loads | Remove the superpowers plugin (it duplicates the kit skills); cut forced skill loads (skills trigger by description) |
| 2 | Narrow tools | Not found. Hooks are deterministic and cost no model tokens | Keep |
| 3 | Forced subagents | Preferences: "fresh subagent argues against" before each script or rule; "parallel agents by default" | Make both conditional |
| 4 | Rules without reasons | Preferences: most rules; anax hard rules give few reasons | Add one reason clause where a rule is not obvious |
| 5 | Reviewer on every step | Repos review once per pull request (end result), not per step | Keep: DoD auditability needs it |
| 6 | "Double-check" | Not found as a phrase. "Done needs outside proof" is verification | Keep |
| 7 | "Think step by step" | Not found | - |
| 8 | Severity tags | superpowers (EXTREMELY_IMPORTANT, ABSOLUTELY MUST); repos use "never" 22-56 times, mostly in hard rules | Remove plugin; leave hard rules |
| 9 | Resources not stated | Preferences never state time or token budget | Add one line |
| 10 | Budget too small | Preferences: stop at 50 API calls per turn. Multi-repo work needs more | Remove the 50-call stop |

Other: preferences repeat repo rules (delivery, review, question format, STE), so one change must be made in 2-4 places. 9 broken MCP plugins add start time.

## DoD365 safeguards

- Present: content check on every outbound tool (DoD ID, markings, .mil hosts, site and Teams paths, e-mail, phone, secrets), nipr_guard, data-boundary hard rule 4.
- Gap fixed: the hook missed 8 outbound tools, among them all plugin MCP servers (Slack, Notion, Jira, Linear, Asana, GitHub plugin): rhope-ops/archimedes_lever pull request 530. Anax gets it in the next kit release.
- Gap open: the hook exists only when a fleet repo is attached. A DoD session without anax or the kit has no scan. REC: start each DoD session with anax attached, or set the hook in organization-managed settings.

## Repo rule text

Not changed: rule text needs the Administrator's approval of exact text, and the kit has a rule freeze until 2026-12-24. Candidates after the freeze: give reasons in anax hard rules 2-6; move NMB "Defaults" procedure lines (2,701 words) into skills.

## Prompt audit (claude-api skill `prompt-audit`, 2026-12-12)

44 findings (High 10, Medium 21, Low 13) over account preferences, NMB, anax, kit and the superpowers plugin. Spot-checked 3 High findings against the code: all true.

| Target | High | Medium | Low |
|---|---|---|---|
| Account preferences | 0 | 3 | 4 |
| no-more-beyond | 2 | 8 | 3 |
| anax | 4 | 1 | 3 |
| kit | 3 | 9 | 3 |
| superpowers plugin | 1 | 0 | 0 |

Top items: S1 superpowers "1 % chance, ABSOLUTELY MUST" injection (remove plugin); K13 skills listed 3-4 times; P1/P2 delegation mandates in preferences; K8 audit skill 24 KB loads on every slow run (move to full-audit.md); N3 NMB sends searches to scout; K7 release steps load on every delivery; K2 app-ui says 720 px but measure.mjs:123 measures [375, 1440]; A1 anax reads docs/standards/app-layout-rules.md, which anax does not have; N1 NMB verify/PROJECT.md says "No GitHub Actions" but AGENTS.md says pull requests run them.

Proposed changes (not applied): `2026-12-12-prompt-audit/` holds one diff per repo (apply with `patch -p1`) and proposed preferences. Kit and anax hunks wait for the rule freeze to end (2026-12-24); anax takes them through a kit release.
