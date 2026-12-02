# Batch delivery: review and CI per part, fleet debt record

Rule T5 of the rule-change skill: before a changed rule line, list what it would fail today in every fleet repo, with a fix plan. Changed line: the default "Batch delivery" of AGENTS.md (new clause: "Start the fresh review and CI of each finished, pushed part at once; do not wait for the other parts of the same release."; the Administrator, 2026-12-02).

This is a process rule with no check, hook or cap: nothing is added or made stricter. Debt: none.

| Repo | Fails today | Fix plan |
|---|---|---|
| Every kit-synced repo | 0 checks | Gets the new text through its kit-update pull request |
| archimedes_lever (kit) | 0 | This change |

debt-check: 21f99d56ed0e
