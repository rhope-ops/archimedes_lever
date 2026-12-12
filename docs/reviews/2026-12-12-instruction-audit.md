# Instruction audit against "10 ways you make Claude Code worse" (2026-12-12)

Scope: the Administrator's account preferences, the session plugins, and AGENTS.md of no-more-beyond (NMB), anax and this kit.
Source of the 10 points: a YouTube summary of an Anthropic article. The article was not found (search 2026-12-12); its numbers (+55 %, +89 %, +23 %, 41 % vs 100 %) are unverified. Direction agrees with Anthropic's public prompt guidance (give reasons, avoid forced process). Confidence: medium.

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
