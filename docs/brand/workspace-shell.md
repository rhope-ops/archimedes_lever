# Rhope Workspace Shell (Superseded by App UI Standard v2.0)

> **Single source of truth:** All HTML WebUI chrome, button sizing, spacing, tutorial, and Teams card rules now live in [`docs/standards/app-ui-standard.md`](../standards/app-ui-standard.md) and `.claude/skills/app-ui/SKILL.md` (Standard Q1–Q4, 2026-12-06).

Retired rules from Workspace Shell v2.0 (2026-12-04) that MUST NOT be used in new or updated apps:

- ~~`0 top band` / floating `position: fixed` red `X`~~ → replaced by **Option C seamless `64 px` USAF Navy + `3 px` Gold top band** (`docs/standards/app-ui-standard.md` §2).
- ~~Brand tile + app name inside the `208 px` left rail~~ → moved into the left cluster of the Option C top band; the rail is **navigation + 4-icon footer only** (§2).
- ~~`36 px` primary / `32 px` compact buttons with `4 px` control radius~~ → replaced by the **DEC 3 18-group button catalog** (`40 × 40 px` utility icons and fixed `120 × 40 px` primary/outcome buttons, `8 px` radius, Default/Icons toggle, anti-sprawl caps in §3).

## Retained Anax WinForms Installer Shell Summary

| App shape | Shell | Example |
|---|---|---|
| Linear 2-step installer (`Choose / Check -> Install`) | **Anax Installer Shell**: `24 px` inset, `8/16 px` grid, fixed-height 2-slot Install view, single selectable `RichTextBox` body, DEC 3 uniform buttons, `BufferedGraphicsManager` bars | Anax (`engine-v72+`) |
| Multi-view operational workspace | **Option C Seamless Top Band + Side-Rail Shell**: `docs/standards/app-ui-standard.md` §2 | Ion, Kanon, Archon, Schima, Anax Admin |

## Tokens

Use the canonical tokens in [usaf.json](usaf.json) and [usaf.css](usaf.css) (USAF Light and USAF Dark v1.3.0, WCAG 2.1 AA contrast-checked).
