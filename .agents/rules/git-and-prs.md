---
trigger: model_decision
description: Apply when committing, branching, pushing, opening or merging pull requests, or running code reviews in rhope-ops repos.
---

# Git, PRs, and Delivery (Antigravity)

- **Git history:** AGENTS.md "Git history" (a hard rule).
- **Work claim:** AGENTS.md "Work claim"; your label is `claimed:gemini`.
- **Behind main:** the `deliver` skill, step 5 (update by merge with the update-branch API; auto-merge only where a ruleset requires checks).
- **Merge authorization:** AGENTS.md "Git history" says whose pull request you may merge.
- **Checks:** AGENTS.md "Checks" and "Guards and checks"; `scripts/check.local.sh` too where it exists.
- **Fresh review (Lanes B & C):** AGENTS.md "Fresh review". In Antigravity, start the reviewer with `define_subagent` + `invoke_subagent` (`Model: "inherit"`, `Workspace: "inherit"`) and give it only the diff and a brief. For guard, security or multi-file changes, prefer a cross-model review (Claude ↔ Gemini) when both hosts are available.
- **Rule hygiene:** AGENTS.md "Lean instructions"; the quarterly subtraction test is `scripts/rule_ablation.py` (it also covers `.agents/rules/` and `user-standing-instructions`): if dropping a rule causes 0/3 regressions, propose deleting it.
- **PR metadata:** the `deliver` skill, steps 3 and 5 (`Lane`, `Review:`, `Hand steps:`, `Friction:` lines).
- **Kit change notes:** the `deliver` skill, "Change notes" (a `docs/changes/<branch>.md` note, never `KIT_VERSION` or `docs/CHANGELOG.md`).
- **Delivery script & skill:** Where `scripts/deliver.py` exists, use `python3 scripts/deliver.py status`, `commit`, and `merge`. Load the `deliver` skill for full delivery steps.
