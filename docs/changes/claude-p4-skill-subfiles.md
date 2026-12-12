PATCH
Instruction audit K7, K8, K6 (audit) and K11 (deliver) (plan 2026-12-12 P4 step 1; DEC 22; freeze exception DEC 4). No rule changed; text moved so it loads only when needed.
- deliver: the kit-only "Change notes" and "Release" sections move to `.claude/skills/deliver/release.md` (kit repo only, not synced); SKILL.md keeps a 1-line pointer (K7). The stale "kit 25.0.2" note is gone (K11).
- audit: the full audit moves to `.claude/skills/audit/full-audit.md` (synced); SKILL.md keeps the slow-run steps (K8). Its "Fleet rules" overlay is merged into the steps (K6).
Projects: run the sync; nothing else to do.
