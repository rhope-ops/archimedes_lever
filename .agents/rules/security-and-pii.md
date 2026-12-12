---
trigger: model_decision
description: Apply when handling personal data, secrets, content-check blocks, denylist setup, or DoD/NIPR data boundaries.
---

# Security, PII, and Data Boundaries (Antigravity)

- Follow `AGENTS.md` ("No reconnaissance", "Secrets and personal data", "Data boundary").
- Run `scripts/check.sh --status` and `scripts/check.sh --content` before pushing or sending content out.
- Load `.claude/skills/personal-data/SKILL.md` for denylist setup or content-check blocks.
