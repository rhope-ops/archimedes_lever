# Fulcrum Workspace Shell

Approved 2026-11-28; updated 2026-11-29 (top header, accent line, and KPI strip reverted per Kanon PR #273 and Ion PR #157).

## When to use which shell

| App shape | Shell | Example |
|---|---|---|
| Linear 3-stage installer (`Choose -> Check -> Install`) | **Top Band (`B + C`)**: 56 px top band + 4 px progress line | RADE (`engine-v48+`) |
| Multi-view operational workspace (4–8+ sections/views) | **Side-Rail Workspace Shell**: Left Side Rail + Content Pane (no top band, accent line, or KPI banner strip) | Kanon (`90-161.Z`), Ion App (`33-332.Z`) |

## Structure

1. **Left Side Rail (`176–220 px` desktop; collapses cleanly below `700 px`):**
   - **Brand block:** App tile emblem, short name, and regulation subtitle.
   - **Primary navigation:** Vertical list of task-first workspace views (for example `Today / Due`, `Your Work`, `All Actions`, `Reviews Due`, `Settings`) with active fill (`primary` in Light / `raised` in Dark) and right-aligned count badges.
   - **Footer:** Compact status and version (clean in production; never show `(FAKE data)` or test-round grading bars outside a test round).
2. **Content Pane (no top chrome band):**
   - **View heading & primary actions:** Calm section title (`<= 75` characters prose measure, `1200 px` single-column cap) with at most 2–3 clear actions.
   - **Queue / table:** Filterable, horizontally scrollable on narrow viewports, with one highlighted selected row.
   - **Detail inspector:** 2-column split (action progress, plain-English guidance, and primary/secondary buttons on left; metadata and recent log on right).

## Tokens

Use the canonical tokens in [fulcrum.json](fulcrum.json) and [fulcrum.css](fulcrum.css) (USAF Blue Light + Fulcrum Dark v2.1.1, WCAG 2.1 AA contrast-checked across every card, table, tree, and input).
