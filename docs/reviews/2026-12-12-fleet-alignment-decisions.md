# Decisions: DoD365 fleet and instruction alignment with "Unhobbling agent harnesses"
Date: 2026-12-12 · By: user (the Administrator), in a grill-me interview

Source guidance: Anthropic, "Unhobbling agent harnesses" (claude.dev blog, 2026-12-08). Audit: `2026-12-12-instruction-audit.md` and `2026-12-12-prompt-audit/`.

| # | Question | Answer | Reason (user's, if given) |
|---|---|---|---|
| 1 | Fleet scope | All 7: ion, archon, schima, kanon, nomos, poros, chrysos | |
| 2 | Audit method | Kit text once (done); each repo's own layer, one agent per repo in parallel | |
| 3 | Rollout | One kit release, then the fleet sync, plus one own-layer pull request per repo | |
| 4 | Kit rule freeze | Lifted only for applying these audit fixes | "I approve this lifting of the freeze explicitly for applying these audit fixes." |
| 5 | Preferences length | Full rewrite, about 500-700 words | Conciseness; align with the guidance |
| 6 | 50-call stop | Replace with a real resource signal | |
| 7 | superpowers plugin | Uninstalled by the user; sweep all skills for narrow or misaligned ones | Repos hold specific skills (DoD PII, data boundary) |
| 9 | Where skills live | Once: general skills in the account plugin; repo-specific skills (personal-data, data boundary/NIPR, round, app-ui, nmb-rules, per-repo verify and deliver) in the repo | |
| 10 | Source of account skills | One plugin in `rhope-ops/archimedes_plugins`, installed or uploaded from there; DoD skills stay in fleet repos | May share skills |
| 11 | Non-Claude tools | They still work in the fleet | Tag so only non-Claude tools read them |
| 12 | Skill sweep | Prompt-audit all account plugins and archimedes_plugins; recommend keep, merge or uninstall; change nothing first | |
| 13 | Turn-end format | One status line plus open questions | GAPs matter most |
| 14 | GAP and CHALLENGE lines | A (recommended option); see also 20 | |
| 15 | APPLIED lines | Only when a rule changes what Claude does in an unexpected way | |
| 16 | Rule test | 1 run each for a one-line rule; 3 runs each for a skill or fleet change | |
| 17 | Drift | Stop only when outcome or scope would change | |
| 18 | STE in chat | Keep | |
| 19 | Non-Claude tagging | Generated `.agents/rules/` pointers with `trigger:` headers to the one source | |
| 20 | GAP lines | In any turn where one exists (unasked question, missing standard, improvement), never filler | "Critically important" |
| 21 | Fixed subagents | First test built-in `/code-review` against `reviewer` on the same past pull requests; keep nipr-auditor and ps51-tester; merge implementer and worker; remove scout | "Test code-review first" |
| 22 | Kit restructure K6-K8 | All 3 in the same release | |
| 23 | NMB | Preferences, account skills and own-layer fixes now; move to the current kit line later | |
| 24 | Open pull requests | Keep no-more-beyond 115 as a draft for the NMB step (read why its 2 checks failed first); archimedes_lever 533 holds the audit record | Easier than deleting work |
| 25 | Proof | 3 fixed tasks per repo type, 3 runs before and after: tokens, minutes, pass/fail, stops | |
| 26 | Executor | One coordinator session: parallel audit; 1 kit pull request for one approval of full text; release and fleet sync; own-layer pull requests | |
| 27 | DoD hook gap | Test an account-level or organization-managed content-check hook; if not possible, the rule "DoD work starts with anax attached" | |
| 28 | Preferences delivery | Full text in one block plus an old-to-new table with reasons; user approves before use | |
| 29 | Caps in the fleet | Audit every cap: source, defect, who reads the limited thing, blocks caused, applicable standard; keep, raise or remove with evidence | Are they arbitrary; does an industry standard apply to an AI? |
| 30 | Cap register (GAP) | Write `docs/standards/caps.md`: every cap with the defect it prevents; a new cap must add a row | Approved |
| 31 | NMB and the kit | Detach: NMB owns its whole AGENTS.md; general fixes copied once (replaces "later" in 23) | The kit is DoD-only |
| 32 | Plan | `docs/plans/2026-12-12-fleet-alignment.md` approved; start P0 and P0.5 | |
| 33 | Permanent eval | `evals/` in the kit runs at each release; warning only for 3 releases, then a block for instruction, skill or agent changes | "make the evaluation task permanent" |
| 34 | Fleet PR pacing | Open fleet-wide pull requests in groups of 3-4; the next group starts when the last one is green (scope: this plan) | 8 PRs at once overloaded the self-hosted runners; 1 ps51 job timed out (kanon, 2026-12-12) |
| 35 | Hook gap fix | 8 PRs that change only the hook matcher line, not a hook-only 1.15.1 (a release comes from main, which holds Kit 2c); all 8 merged 2026-12-12; ion and kanon merged with the known red C2 step | Close the gap today |
| 36 | Extra kit release | Approved: "i approve a second release this week. this is important." It applies to 1.16.0 (Kit 2c, MINOR), cut after the engine relocks | Update (2026-12-12): the other coordinator (Anax Phase 2) releases it as 2.0.0 (MAJOR), on the Administrator's yes in that session; 1.16.0 is not cut. |
| 37 | C2 comments in ion and kanon | Ride the engine-v86 relock PRs (one paste rebuild and one device run proof per app); ion patch ready: `2026-12-12-fleet-alignment/ion-c2-comments.patch` | The comments are embedded in the gov-device pastes Update: the relock PRs merged first, so the comments went in ion#308 and kanon#431; the C2 step is soft (WARN), so it never blocked a merge. |
| 38 | Pacing | The P3 audit started in parallel once P0.6 stalled; P2 and P3 do not depend on P0.6. | coordinator |
| 39 | Results e-mail (anax, schima) | Trash right after intake; the conflicting project rule and docs/rules/results-email.md are removed (anax#393, schima#130). | the Administrator: "right after intake." |
| 40 | Own-layer fixes | ion#309 "lane C" becomes Lane B and hard rule 9 ("fix stale Lane C reference."; merge at 602c0ec: "Yes, merge at 602c0ec"); archon#122 names docs/PRIVACY_GATE.md ("fix Archon privacy gate."). | the Administrator |
| 41 | Drift hand-off | Stale references and fossils from P3 go to the Anax Phase 2 coordinator ("pass along findings the coordinator session can remediate"); kanon K8 (live-call guard) first. | the Administrator |
| 42 | Group C | kanon K6: gate names runner local-checks. K7: reword to real behavior. Duplicate rules: remove, show exact text, approve each PR head (Lane B). ion I5, I6: leave as they are. | the Administrator (question dialog) |

## Open questions
- None that block the plan. Check the claude.ai docs on plugin upload and sharing before the skill move (10).

## Assumptions
- Claude Code does not load `.agents/rules/` · kit layout and Claude Code behavior · high
- Antigravity reads `.agents/rules/` by `trigger:` header · kit rule files · medium
- Kit text is the same in all 7 repos, so a repo audit covers only its own layer · kit sync design · medium until drift is checked
- claude.ai syncs uploaded plugins into Claude Code (`~/.claude/plugins/synced/`) · this session's file layout · medium

## Next step
Plan approved (32): `docs/plans/2026-12-12-fleet-alignment.md`. P0 and P0.5 start 2026-12-12.
