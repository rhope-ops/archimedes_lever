# Speed and batch rules: fleet debt record

Rule T5 of the rule-change skill: before a changed rule line, list what it would fail today in every fleet repo, with a fix plan. Changed lines: the new default "Batch delivery", the default "Decisions" and the hard rule "Guards and checks" of AGENTS.md (plan: [2026-12-01-speed-rules-plan.md](2026-12-01-speed-rules-plan.md)).

No check, hook or cap is added or made stricter: the lines are rule text only. A kit-synced repo fails no check from this change; it gets the new text through its kit-update pull request.

| Repo | Fails today | Fix plan |
|---|---|---|
| kanon, ion, schima, archon, anax, 65-601.Z, 36-3003.Z, SPAR, sofos, icf (kit-synced, as `.check.lock` shows at sync time) | 0 checks. A project rule that says "one worker at a time" or "ask before a CI speed-up" would now conflict; the kit-update pull request searches "Project rules" and names each one | One kit-update pull request per repo, synced from the kit merge commit, all started at the same time |
| archimedes_lever (kit) | 0 | This pull request |

Fixes of the conflict check (MAJOR 1-3, approved 2026-12-01) change only rule wording, no check: the table above holds.

debt-check: 16a453e46db0
debt-check: 05a3981f6d80
