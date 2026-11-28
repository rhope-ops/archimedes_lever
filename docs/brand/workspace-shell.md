# Fulcrum Workspace Shell Hybrid

Approved by the Administrator, 2026-11-28 (for Kanon, Ion App, and future multi-view operational apps).

## When to use which shell

| App shape | Shell | Example |
|---|---|---|
| Linear 3-stage installer (`Choose -> Check -> Install`) | **Top Band (`B + C`)**: 56 px top band + 4 px progress line | RADE (`engine-v48+`) |
| Multi-view operational workspace (4–8+ sections/views) | **Workspace Shell Hybrid**: Left Side Rail + Slim Contextual Top Header | Kanon (`90-161.Z`), Ion App (`33-332.Z`) |

## Structure

1. **Left Side Rail (`208 px` desktop; collapses to top strip below `700 px`):**
   - **Brand block:** 32 px app emblem, uppercase short name, regulation/status subtitle (`<reg> · FAKE` in test mode).
   - **Primary navigation:** Vertical list of workspace views (e.g., `Your Work`, `All Actions`, `Reviews Due`, `Settings`) with active fill (`primary` in Light / `raised` in Dark) and right-aligned count badges.
   - **Footer:** Compact status + version (`Flows: Running · vX.Y.Z`).
2. **Slim Contextual Top Header (`46 px` min height) + `3 px` Accent Line:**
   - **Left:** Breadcrumb (`Section › Item`), active step/stage chip (`Step 8 of 12`), and due/status badge.
   - **Right:** At most 2–3 screen-level actions (`Refresh`, `Feedback`).
   - **Accent line:** `3 px` solid bar directly below the header (`#00539F` USAF Blue in Light; `#EB653B` Fulcrum Ember in Dark).
3. **Dense Content Pane:**
   - **KPI summary strip:** 2–4 compact metric cards (`1–2` lines each).
   - **Queue / table:** Filterable, horizontally scrollable (`overflow-x-auto`) on narrow viewports, with one highlighted selected row.
   - **Detail inspector:** 2-column split (action progress + wave/check cards + primary/secondary buttons on left; metadata & recent log on right).

## Tokens

Use the canonical tokens in [fulcrum.json](fulcrum.json) and [fulcrum.css](fulcrum.css) (USAF Blue Light + Fulcrum Dark v2.1.1, WCAG 2.1 AA contrast-checked).
