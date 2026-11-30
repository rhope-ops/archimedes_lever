# Universal theme: color and surface inventory (2026-11-30)

Step 1 of the universal-theme task ("Kit · Universal theme and colors · 2026-11-30"). This is a read-only scan. No file in any app repo was changed.

- As of: 2026-11-30 15:14 CST. Heads: anax 8d7ddd6, ion ee4399e, kanon f6dc260, schima 7c8321f, sofos-source e54c5dc, icf 1685173, kit d9354f3.
- Method: an Explore subagent grep scan. The counts include `#RRGGBB`/`#RGB` and PowerShell `@(r,g,b)` triplets. They leave out tests, content/bank JSON, paste bundles and the sofos copy. They do not catch bare hex (`kanon/docs/palette.json`, `$PalHex`), `hsl`, `color-mix` or named colors. Count accuracy: medium.
- Not final: the Anax ICF palette session (W4-UI) was still running at scan time. Take the color values again after it merges.

## Decisions for this task (the Administrator, 2026-11-30; scope: the universal-theme task)

- Order: inventory, then a plan for approval, then `/ui-design` for the palette, then one pull request per repo.
- Tokens live in the kit (rhope-ops/archimedes_lever).
- Compare Fulcrum and USAF before choosing a base.
- In scope: one token source with a generator, a contrast check in `check.sh` (WCAG 2.1 AA / Section 508), colorblind-safe status colors (with an icon or text next to each), and dark and Windows high-contrast mode for the PowerShell windows.
- The rollout waits until the color work in other sessions merges. The fleet audit runs later, in its own session.

## Four token systems now

1. **Fulcrum Minimal 2.1.1** (kit): `docs/brand/fulcrum.json` builds `fulcrum.css` through `scripts/fulcrum_palette.py --write`. It has 37 colors, light, dark, `data-theme` and forced-colors. It is copied into anax, ion, kanon, schima and sofos-source. Only `kanon/index.html:13` links it.
2. **RADE `engine/ui-tokens.json`** (anax): USAF light + Fulcrum dark. It builds `rade_ui.ps1:104-126` (an RGB hashtable, each token with a SystemColors role) and the `index.html` token block (`scripts/ui_tokens.py`). It is copied into kanon T22 and into ion.
3. **ICF tokens** (`icf/styles/10-tokens.css`): hand-copied into icf, sofos and schima. Their stated source, rhope-ops/icf-source, is not in this scan.
4. **`kanon/docs/palette.json`**: bare hex, 23 colors. It feeds the T22 window and the Office outputs.

Also: `scripts/timeline.py:110-115` (kit copy) has its own GitHub-like palette of 20 colors, and `scripts/build_site.py:54` sets theme-color #F3EEE4 / #15171D.

## Surfaces

| Repo | Surface | Type | Colors at | Method | Distinct | Dark / contrast mode |
|---|---|---|---|---|---|---|
| anax | index.html | static page (generated token block) | :20-26, 78-80, 99-116 | CSS vars | 35 | prefers-color-scheme, data-theme, prefers-contrast, forced-colors |
| anax | RADE window | PowerShell WinForms | `engine/ui-tokens.json:3-92` → `rade_ui.ps1` | RGB hashtable + SystemColors role | 26 + 26 | AppsUseLightTheme; HighContrast → SystemColors (`rade_ui.ps1:146-172`) |
| anax | logos (6 SVG) | SVG | assets/logo | hex | 7 | separate light/dark files |
| ion | index.html | static page | :20-40, 106-125 | CSS vars | 31 | yes, plus contrast and forced-colors |
| ion | Ion window | PowerShell WinForms | `src/app/Ion-Window-theme.ps1:52-63` | hex hashtable | 25 | AppsUseLightTheme; no HighContrast handling seen |
| ion | F03 breach digest | flow e-mail HTML | `flow/solution/defs/Ion-F03…json:501-541` | inline style | 3 | no |
| ion | IonTrainingAcks form | SharePoint form JSON | `schemas/forms/IonTrainingAcks.form.json:5-62` | inline hex | 5 | no |
| kanon | index.html | static page on fulcrum.css | :17-21, 96-116 | CSS vars on --fm-* | 41 | yes, plus contrast and forced-colors |
| kanon | list-mockup.css | SharePoint list mockup | `templates/list-mockup.css:3-6` | CSS vars | 28 | yes |
| kanon | T22 window | PowerShell WinForms | `scripts/gov/90161Z-T22-theme-r22.ps1:728-745`, `T22-window-r22.ps1:412-414` | RGB + bare hex | ~40 | yes, plus HighContrast (`theme:1749-1797`) |
| kanon | forms ×3 | SharePoint form JSON | `schemas/forms/PFM*.form.json:5-70` | inline hex | 5 | no |
| kanon | T21 links page | PS-generated HTML | `T21-make-r14.ps1:82-87` | inline hex | 6 | no |
| kanon | Word template and generators | Word | CRM_A12-1.docx, `New-Publication.ps1:215`, `build_messy_draft.py:125` | Office theme colors | 5 | no |
| schima | app/schima.html | static app | :13-40, 124 | CSS vars (ICF tokens) | 40 | dark default + toggle; no prefers-color-scheme; forced-colors yes |
| schima | social-preview.html | generated | social_preview.py | hex (Fulcrum) | 5 | no |
| sofos-source | site/dist | static PWA | `styles.css:12-60, 122, 641` | CSS vars in @layer | 70 (+9 rgba) | auto/light/dark, forced-colors |
| sofos-source | pictures-svg.mjs | JS-generated SVG | — | hex | 8 | no |
| sofos-source | helper-page-template.html | Python-generated | helper_page.py | CSS vars | 19 | yes |
| sofos-source | triage report | Python-generated HTML | `triage_telemetry.py:251-255` | inline hex | 5 | no |
| icf | styles.css | compiled from `styles/*.css` | `styles/10-tokens.css` | CSS vars | 67 | light on PC, dark on touch; forced-colors |

Generated, never edited by hand: anax/kanon/schima/ion paste bundles, `sofos/` (copy of site/dist), schima social preview.

Surfaces that cannot use CSS: WinForms windows (anax, ion, kanon T22), SharePoint form JSON, flow e-mail, Word, the PS console (ConsoleColor). Limits beyond "no CSS vars" for forms, e-mail and Word: a guess.

## Fleet summary

- About 248 distinct colors (+~10 bare-hex only).
- Near-duplicate groups:
  - navy/ink: #0B2545, #081B33, #0E1A2B, #1B2430, #1B1F2A, #16202E
  - AF blue: #00539F, #00308F
  - yellow: #FFCD00, #FFD520
  - warning: #8A5A00, #855700, #9A5B00
  - red: #8B1A1A, #A3241A, #A3201B, #A3262A, #C8102E
  - green: #176B3A, #11683A, #1F6B31, #2E8540, #2E7D4F, #1F7A45
  - light page: #F4F6F9, #EDF1F5, #EEF1F5, #F6F7F9, #F7F8FA
  - dark page: #15171D, #0A111C, #0E141C, #0F141A, #111317
  - dark blue: #8DB8F0, #8DB4EC, #7FA8F0, #7FB2EC, #7FB0FF

## Decisions a shared theme must respect

- `anax/docs/ui-standard.md:20-22`: B10, one role per color, text 4.5:1, non-text 3:1; B11, each token has a SystemColors role; B12, Sofia Sans with a Segoe fallback.
- `anax/docs/DECISIONS.md:21`: light = USAF colors (Band #081B33, yellow #FFCD00); dark = Fulcrum; a contrast theme wins. This replaced `:72`, "Fulcrum everywhere".
- `anax/docs/window-design.md:33`: #FFCD00 (was #FFD520). `kanon/docs/palette.json` still has #FFD520.
- `kanon/docs/palette.json` (DEC-BRAND, 2026-11-28): AF yellow only as a fill, never as text on white. `kanon/docs/DECISIONS.md:549`: one palette file; AF ultramarine blue dominant.
- Logo tile: cream in light, blue #00308F in dark (anax:15, ion:14, schima:14, sofos-source:76). The ICF header mark (`icf/styles/30-components.css:22-23`) does the opposite, following the older `schima/docs/DECISIONS.md:15`. It looks stale.
- `schima/docs/DECISIONS.md:9`: the in-app palette is the ICF tokens; Fulcrum stays on logos and READMEs only.
- `kanon/docs/style-standard.md`: writing style only, no color rules.

## Contrast: Fulcrum against USAF (ICF tokens)

Computed with the WCAG 2.1 relative-luminance formula on 2026-11-30. Fulcrum values are from `docs/brand/fulcrum.json` 2.1.1; USAF values are from `icf/styles/10-tokens.css`. `fulcrum_palette.py` printed `FULCRUM PASS`.

| Pair | Fulcrum light | USAF light | Fulcrum dark | USAF dark |
|---|---|---|---|---|
| Text on page | 15.5 | 15.4 | 15.5 | 15.9 |
| Muted text on page | 5.6 | 6.4 | 7.9 | 7.8 |
| Link/accent text on page | 5.6 | 6.8 | 5.5 | 7.9 |
| Accent fill vs page | 3.2 | 6.8 | 5.5 | 7.9 |
| Button text on accent | 4.9 | 7.7 | 5.5 | 8.0 |
| Border vs page | 1.2 | 1.3 | 1.4 | 1.6 |
| Error text on page | 6.4 | 6.7 | 8.5 | 8.3 |
| Success text on page | 5.7 | 6.0 | 9.3 | 9.8 |

- Both pass AA for text. Fulcrum light has the least margin on the accent fill (3.2) and button text (4.9).
- Borders are 1.2–1.6 in all four. Where a border is the only visible edge of a control, it fails WCAG 1.4.11 (3:1).

## Open questions (sent to "Kit · Fleet milestones M1–M7", 2026-11-30)

1. The state of W4-UI per repo.
2. Where the approved W4 palette spec is; whether dark is Fulcrum Dark or USAF Dark.
3. What `rade_tokens.py` and `ui-tokens.json` are generated from.
4. Whether a plan already exists to move the tokens to one source.
5. What this task must not touch while the milestones run.
