---
trigger: model_decision
description: Apply when committing, branching, pushing, opening or merging pull requests, or running code reviews in rhope-ops repos.
---

# Git, PRs, and Delivery (Antigravity)

- **Git history:** Never force-push, rewrite published history, reset, clean, stash, or discard work to make state look synchronized. Update branches by merge only. Never push directly to `main` or use `--no-verify`.
- **Merge authorization:** Merge only pull requests opened for this work (by this session or its subagents), unless the Administrator names another PR explicitly.
- **Checks:** Run `scripts/check.sh` on the head commit before merging (and `scripts/check.local.sh` when separate). Do not weaken guards or skip tests to make a check pass.
- **Fresh review (Lanes B & C):** Run an independent reviewer via `define_subagent` + `invoke_subagent` (`Model: "inherit"`, `Workspace: "inherit"`) passing only the git diff and a concise brief. Instruct the reviewer to report only findings that change behavior, results, or safety for a user (drop wording/style nits except in rules or user-followed text). Self-review forces Lane C (ask the Administrator before merging).
- **PR metadata:** Include the merge lane (`Lane A/B/C`), `Review: <reviewer>, <model>, <result>` (or `Review: none (lane A)`), `Hand steps: <steps or none>`, and `Friction: <slowest step + time; count of extra kit files touched, or none>` in the PR body.
- **Kit change notes:** Non-release PRs in `archimedes_lever` add `docs/changes/<branch>.md` (line 1: `MAJOR`, `MINOR`, or `PATCH`) instead of editing `KIT_VERSION` or `docs/CHANGELOG.md`.
- **Delivery script & skill:** Where `scripts/deliver.py` exists, use `python3 scripts/deliver.py status`, `commit`, and `merge`. Load the `deliver` skill for full delivery steps.
