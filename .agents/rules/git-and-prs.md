---
trigger: model_decision
description: Apply when committing, branching, pushing, opening or merging pull requests, or running code reviews in rhope-ops repos.
---

# Git, PRs, and Delivery (Antigravity)

- Follow `AGENTS.md` ("Git history", "Two lanes", "Claim first", "Fresh review", "Commands").
- Follow `.claude/skills/deliver/SKILL.md` for commits, PR metadata, kit change notes, and merges.
- Run `bash scripts/writer_check.sh` before editing; start fresh reviews with `define_subagent` + `invoke_subagent` (`Model: "inherit"`, `Workspace: "inherit"`).
