# Universal theme: impeccable audit and critique (2026-11-30)

Target: a scratch copy of `schima/app/schima.html` (origin/main) with the proposed USAF Light and USAF Dark token values (docs/reviews/2026-11-30-theme-proposal-draft.json, "my pick"). Run by a delegated agent with the ui-design skill's impeccable pack (`audit`, then `critique`), read-only. Critique ran in one context (no sub-agents): DEGRADED per the pack.

## Results

- Audit 13/20 (A11y 2, Perf 3, Theming 3, Responsive 2, Integrity 3). 33 token pairs per theme measured: 0 WCAG AA fails. Rendered text scan at 1366 and 400 px: 0 fails, no horizontal scroll.
- Critique 24/40 (Status 3, Real world 2, Control 3, Consistency 2, Error prevention 3, Recognition 3, Flexibility 3, Minimalism 1, Recovery 2, Help 2).
- Colorblind (Machado 2009, CIEDE2000): teal progress vs green passed is 4.6 (light) / 3.9 (dark) under tritanopia, so near-identical; 26+ under deuteranopia and protanopia.

## Palette findings (for the lock)

1. Teal too close to green for tritanopia. Proposed: light `#0B4F5C` (9.18:1 on white, 7.83 on the running row), dark `#A6E8EC` (12.65 on the window, 9.16 on the track); still borderline, so progress also needs its own form (a bar, not a word chip). Contrast re-measured in the main session.
2. Focus ring is close to the main-action blue (1.50 light, 1.64 dark); the 2 px offset keeps it visible.
3. Header band needs its own focus token (`--band-focus`): light `--focus` on the navy band is 1.33.
4. Placeholder text needs a token (`--muted`): the browser default #757575 is 3.14 on the dark field fill.
5. Violet is unused; remove it.

## Page findings (Schima UI task, not the lock)

- Builder fields show no focus ring (`outline:0` at line 96 wins over `:focus-visible`).
- Green and amber are used as category labels (block types, "Standard M365", "Unit Hub"), so status colors carry two meanings.
- "PCS Continuity Score 83%" uses green; it is progress (teal).
- Blue on non-actions (numbers, section triangles).
- Header: 9 equal-weight buttons; at 400 px the table squeezes and cuts columns; jargon in copy ("Mad Libs", "not_equals").
- Print styles keep old values (a rule line under the band in print).
