MINOR
Agents (plan 2026-12-12 P4 step 2; DEC 21; test record docs/reviews/2026-12-12-agents-test.md):
- Fresh review (AGENTS.md Default 11): `/code-review` at medium on the branch, then `reviewer` for the lane and guard verdict. "Small change" keeps `reviewer` alone. In the test, `/code-review` found 10 MAJOR to 1 and 8 of 11 known findings to 4.
- `scout` is removed (a search needs no agent); `implementer` is merged into `worker` (writer check, draft PR, 400-line limit, PowerShell header and ASCII, no guard edits, checks before push).
- Agent reports and the resume prompt lose their word caps (audit K5; caps register rows 9, 10). reviewer.md names the current verify skill (K3).
- delegate: the "Fleet rules" overlay is merged into the steps (K6).
Projects: run the sync, then delete `.claude/agents/scout.md` and `.claude/agents/implementer.md` (a sync does not delete files).
