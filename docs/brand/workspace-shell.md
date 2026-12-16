# Rhope Workspace Shell (Superseded by App UI Standard v2.0)

> **Single source of truth:** All HTML WebUI chrome, button sizing, spacing, tutorial, and Teams card rules now live in Anax `docs/standards/app-ui-standard.md` (locked via `anax.lock.json`) and `.claude/skills/app-ui/SKILL.md` (Standard Q1–Q4, 2026-12-06; moved to Anax 2026-12-16).

Retired rules from Workspace Shell v2.0 (2026-12-04) that MUST NOT be used in new or updated apps:

- ~~`0 top band` / floating `position: fixed` red `X`~~ → replaced by **Option C seamless `64 px` USAF Navy + `3 px` Gold top band** (Anax `docs/standards/app-ui-standard.md` §2).
- ~~Brand tile + app name inside the `208 px` left rail~~ → the app name moved into the left cluster of the Option C top band (no app logo there since engine-v86); the rail is **navigation + 4-icon footer only** (§2).
- ~~`36 px` primary / `32 px` compact buttons with `4 px` control radius~~ → replaced by the **DEC 3 18-group button catalog** (`40 × 40 px` utility icons and fixed `120 × 40 px` primary/outcome buttons, `8 px` radius, Default/Icons toggle, anti-sprawl caps in §3).

## Tokens

Use the canonical tokens in [usaf.json](usaf.json) and [usaf.css](usaf.css) (USAF Light and USAF Dark v1.3.0, WCAG 2.1 AA contrast-checked).
