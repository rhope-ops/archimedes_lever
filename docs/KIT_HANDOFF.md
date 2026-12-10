# Kit handoff: archimedes_lever

Kit · Fleet coordinator, Phase 2

Updated: 2026-12-10 16:45 CST, by session "Kit · Fleet coordinator, Phase 1 · 2026-12-10 · #510". The next coordinator archives this session at its first wake (delegate "Child sessions" step 8).

## State

- Kit `origin/main` 3c5c1a5. Plan: docs/plans/2026-12-10-unify-shell-in-anax.md. Phase 1 is done (rows 1a to 1e merged or closed; DECISIONS 2026-12-10).
- Freeze (to 2026-12-24) allows the shell removal, Phase 3 and the delegate archive step (#516).
- Six skills are account skills now (#518 to #523): delegate, handoff, data-change, personal-data, verify, audit. Kit copy = account text plus "## Fleet rules". The Administrator uploads `docs/account-skills/<name>/SKILL.md` at claude.ai.
- Kanon D6 item 1: Windows runner failures 8 to 2 (#422, #424, #425, #426, #427). #428 (round-bundle path) was open at hand-off; it leaves 1: WebBridge PnP bootstrap ("Expected declined FAIL, got FAIL PnP.PowerShell not installed"), an Anax engine cause (non-interactive on the runner service), for engine-v86.
- Engine: last tag engine-v84; next is engine-v86 in Phase 2 (D5). Anax README line check merged (#376); weekly engine release rule (#377).
- Open fleet PRs, one search: https://github.com/pulls?q=is%3Apr+is%3Aopen+repo%3Arhope-ops%2Farchimedes_lever+repo%3Arhope-ops%2Fanax+repo%3Arhope-ops%2Farchon+repo%3Arhope-ops%2Fion+repo%3Arhope-ops%2Fkanon+repo%3Arhope-ops%2Fschima

## Open before or in Phase 2

1. Anax `window` workflow: no green run of its 3 shards on main yet (they were cancelled or queued on 2026-12-10). Confirm green before Phase 2a.
2. The Anax PnP bootstrap fix rides in engine-v86 (Phase 2b).
3. Phase 1 row 1d: the Administrator fills the Incident column of docs/reviews/2026-12-10-check-incident-map.md; each "none" row is a Lane B removal question.
4. Drift between account and kit skill copies has no check (REC: a one-line check, ask the Administrator).
5. Kanon local-mode offices without Id still match by symbol only (pre-existing MINOR, #427 review).

## Phase 2 (start now): plan rows 2a to 2d

- Settle the two "Unknowns" in the plan first (files the shell imports; which tool builds app HTML from the Anax lock).
- Delegate start question: ask the Administrator narrow or wide.

## Do not

- Start an engine release outside Phase 2b (D5).
