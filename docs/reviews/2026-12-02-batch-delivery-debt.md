# Batch delivery: review and CI per part, fleet debt record

Rule T5 of the rule-change skill: before a changed rule line, list what it would fail today in every fleet repo, with a fix plan. Changed line: the default "Batch delivery" of AGENTS.md (new clause: start the fresh review and the checks of each finished, pushed part at once, and one final check run on the head of the release branch; the Administrator, 2026-12-02; final text in docs/DECISIONS.md).

This is a process rule with no check, hook or cap: nothing is added or made stricter. Debt: none.

| Repo | Fails today | Fix plan |
|---|---|---|
| Every kit-synced repo | 0 checks | Gets the new text through its kit-update pull request |
| archimedes_lever (kit) | 0 | This change |

debt-check: d1ace63d655a
