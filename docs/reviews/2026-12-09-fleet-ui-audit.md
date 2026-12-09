# Fleet UI audit (2026-12-09)

Deep visual audit of the fleet app pages and the shared app shell, with the Impeccable `audit` and `critique`
rubrics and the `app-ui` skill. Goal: the visuals clean-up that users keep asking for.

## Scope and method

| Item | State |
|---|---|
| ion, kanon, schima | Audited. Page built from `origin/main` of each repo on 2026-12-09. |
| anax (Admin page), archon (main + template review) | Audited later the same day, after the Administrator allowed the attach. Read-only; no fix PR yet. |
| Shared shell (`docs/templates/app-shell/`) | Audited through the 3 apps. The 3 apps carry shell CSS one alias line older than the kit (`.btn-ok`); no shell finding depends on that line. |
| nomos, poros, chrysos | Frozen. Not in scope. |

Method: Playwright (Chromium), 1440x900 and 390x844, Light and Dark, `deviceScaleFactor` 1. Each app ran over
`file://` with invented data (mock bridge on 127.0.0.1 where a view needs data). Contrast, target sizes, overflow
and geometry are measured in the page, not judged by eye. One audit agent per app (read-only); shell findings
checked again against the current kit shell by the orchestrator.

Not reached in any app: the session-ended veil, the update banner with a real version file, Icons button mode,
200% zoom.

## Counts

| App | MAJOR | MINOR | Total |
|---|---|---|---|
| ion | 9 | 14 | 23 |
| kanon | 5 | 9 | 14 |
| schima | 8 | 11 | 19 |
| anax | 4 | 4 | 8 |
| archon | 7 | 4 | 11 |
| **Total** | **33** | **42** | **75** |

Each finding line below names its cause (shell or app).

What passes in all 3 apps: 0 console errors; top band 64 px + 3 px gold; logo and red X 40x40 and centred;
rail 208 px; Sun and Moon never both visible; tutorial logo 128x128; focus rings 2 px and at least 3:1.

## Cross-app patterns (same defect in 2 or more apps)

| Pattern | Apps | Where to fix |
|---|---|---|
| Rail status line cut off ("Not connected..." unreadable) at 390 px, and at 1440 px for long text | ion, kanon, schima | **Shell** (fixed in this PR) |
| Status chip tone wrong: an open or needs-review item shows green or no tone; warn chips use the reserved Your-Turn yellow | ion, kanon, anax, archon | App (each app maps status to tone). REC: add a shared status-to-tone helper to the shell in a later kit release. |
| More than 1 primary (blue) button on a screen, often one per row or card | ion, schima, anax, archon | App |
| Duplicate actions across views | kanon, schima, anax | App (design call: which view keeps the action) |
| Native checkboxes 18x18 | ion, schima | Shell. Passes WCAG 2.5.8 by the spacing exception; MINOR. |
| Type steps too close: 13 / 13.5 / 14 px side by side; 6 to 17 sizes per view | all 5 | Shell + app. REC: a 5-step scale in the UI standard (proposal, needs approval). |
| Off-grid gaps (6, 10, 12, 14, 18, 20, 32 px) against the 8/16 grid | ion, kanon, schima, archon | Mostly app inline styles |
| Stacked rail at 390 px takes 150 to 190 px of height; the tour card covers the controls it explains | ion, kanon, schima, archon | Shell (design call; proposal only) |

## Shell findings and fixes

| ID | Sev | Finding | Fix in this PR |
|---|---|---|---|
| SH-01 | MAJOR | `.rail-status` is `nowrap` + ellipsis. At 390 px the status runs to x=645 and only 98 px shows; at 1440 px a long status shows 191 of 352 px. (SCH-10, KAN-02) | Status wraps at all widths; in the stacked rail a long status moves to its own row, a short one stays on the icon row. After: 358 of 358 px visible at 390, 191 of 191 at 1440. |
| SH-02 | MAJOR | Tutorial view hint uses `inline-alert--ok` (success green) for neutral help. (ION-01) | New `inline-alert--info` (info tone, same tokens as the standalone banner); hint uses it. Contrast 7.83:1 Light, 9.88:1 Dark. |
| SH-03 | MINOR | Red X is 12 px from the right edge at 390 px; the standard says 16 px. (SCH-11) | Top band side padding 16 px at all widths. |
| SH-04 | MINOR | Unselected segmented options have no edge and read as labels. (KAN-11, ION-12) | Not fixed: changes the approved D3 look. Proposal for the Administrator. |
| SH-05 | MINOR | Table cells use `vertical-align: top`, so short text sits above the row buttons. (ION-11) | Not fixed: `top` is right for long-title tables. REC: `middle` for rows with no wrapped title, by a modifier class. |
| SH-06 | MINOR | Heading levels differ across shell modals (Help, End, Tutorial use h2; app modals use h3; only Settings has h1). (SCH-14) | Not fixed. REC: one rule in the UI standard (h1 per view, h2 per modal). |
| SH-07 | MINOR | 18x18 checkboxes (`shell-option-c.css:13`). | Not fixed (passes 2.5.8 by spacing). REC: 20 px in a later release. |

Proof (before/after, ion built with the new shell, 390 and 1440, Light and Dark, no horizontal overflow):
`assets/2026-12-09-fleet-ui-audit/shell/before-light-390.png`, `after-light-390.png`, `before-light-1440.png`,
`after-light-1440.png`. A shell fix reaches an app only after that app syncs the kit (`kit-update`).

## ion (23 findings)

MAJOR, app: ION-02 scan error only in a 4 s toast while the card says "Ready"; ION-03 rail status always shows
"Ion - v0.9.0" and hides "Not connected"; ION-04 two primaries on Scan, Breach (form open) and Home (update);
ION-05 placeholder-only labels, clipped Site placeholder; ION-06 `.sr-only` leaks out of the table wrapper:
200 px overflow on Breach and 329 px on Training at 390 px; ION-08 an Open complaint shows a green chip;
ION-09 a fresh Home with zero scans says "All findings remediated."; ION-21 standalone sample data uses
`example.invalid` hosts (hard rule 4 allows only `https://usaf.dps.mil/sites/<site>`).
MAJOR, shell: ION-01 (SH-02).
MINOR: ION-07 (SH-07; rated MINOR here, as it passes WCAG 2.5.8 by spacing); ION-10 card gaps 32 px; ION-11 (SH-05); ION-12 (SH-04); ION-13 Update shows twice, mustard band chip;
ION-14 Home hero button 180x52; ION-15 13/13.5/14 px; ION-16 "Open Complaints" KPI counts closed items;
ION-17 "No findings match filter" when no findings exist; ION-18 stacked rail and tour card height;
ION-19 Settings rows misaligned, Save below the fold; ION-20 20 inline styles; ION-22 7-column tables scroll
at 390 px with no cue; ION-23 "Start a scan" card has a one-side accent bar (craft-floor ban).
Fix PR: ion `claude/ui-audit-fixes-2026-12-09` (see the PR list below).

## kanon (14 findings; KAN-15 dropped)

MAJOR, app: KAN-01 on a live bridge, when the lists call fails or hangs, Home and Drafts show seed rows and nav
badges as real data, and the error card never shows (`listsLive` set by `applyState`); KAN-03 "Needs Review"
chip is green (status map falls through to ok); KAN-04 `.cell-sub` is 3.53:1 in Light (`opacity:.75`);
KAN-05 Initial Setup on Home and Settings, and Quick Launch repeats the rail nav.
MAJOR, shell: KAN-02 (SH-01, fixed).
MINOR: KAN-06 warn chips use the reserved Your-Turn yellow; KAN-07 Drafts action card has 9 buttons (rule: 4);
KAN-08 row actions stack on wrapped titles, numbers break mid-ID; KAN-09 Status and Actions columns off-screen
at 390 px; KAN-10 off-grid gaps; KAN-11 (SH-04); KAN-12 raw file input in setup step 2; KAN-13 tour card covers
the table it explains; KAN-14 60 px empty card; KAN-15 dropped (the reduced-motion rule is standard practice).
Fix PR: **blocked**. Open kanon PRs #413 (draft) and #414 change `app/src/kanon.js`, `kanon.css` and
`app/kanon.html`. The fix worker stopped before any edit. REC: merge or close #413 and #414 first, then fix
KAN-01, 03, 04, 06 on fresh main.

## schima (19 findings)

MAJOR, app: SCH-01 Step 3 has 2 primaries and the blocked Download is grey while Save is blue; SCH-02 "Clone &
Take Over" is primary in every flagged row; SCH-03 body text 10.9 to 11.8 px and badges 9.5 to 10 px; SCH-04
token remove buttons 14x10; SCH-05 Advanced inputs and selects 16 px high; SCH-06 13 job-card buttons use raw
emoji (standard: none); SCH-07 duplicate actions (OneDrive connect x2, Import x2, Details, Binder, Download);
SCH-08 79 inline styles, 45 off-grid px values.
MINOR: SCH-09 13 to 17 font sizes per view; SCH-10 (SH-01, fixed); SCH-11 (SH-03, fixed); SCH-12 inactive wizard
border 1.29:1 Light, 1.19:1 Dark; SCH-13 (SH-07); SCH-14 (SH-06); SCH-15 stacked rail height; SCH-16 Step 1 has
no primary and 13 equal cards; SCH-17 Advanced toolbar 5 buttons; SCH-18 300 px empty space on Step 3;
SCH-19 select-all checkbox with no label at 390 px.
Fix PR: schima `claude/ui-audit-fixes-2026-12-09` (see the PR list below).

## anax Admin page (8 findings)

Page: `engine/admin/anax-admin.html` (source `engine/admin/src/`). Measured clean: 0 contrast fails, 0 targets
under 24 px, top band and rail geometry, Sun/Moon, no bar over 3 buttons.
MAJOR, app: ANX-01 Applications shows a blue Repair on every app card (3 primaries on a 3-app screen,
anax-admin.js:101); ANX-02 Recovery shows a blue Restore on every card, and Back up repeats the Applications
action (anax-admin.js:103); ANX-03 when the apps load fails, the red error and "No installed applications found"
show together, and neither says how to recover (anax-admin.js:91, :150); ANX-04 the Applications filter also
filters Recovery, which then says "No installed applications found" (from code, anax-admin.js:80-92, :122; not
reproduced in a browser).
MINOR: ANX-05 "Needs repair" is plain grey text with no tone; ANX-06 apps with no runner show faded buttons and no
visible reason; ANX-07 developer words in user text ("Option C workspace", "Two-Lock"); ANX-08 (shell) the
Settings placeholder reads like a saved value.
Fix PR: not started (read-only attach). REC: one anax PR for ANX-01 to ANX-05.

## archon (11 findings)

Pages: `app/archon.html` and `app/template-review.html`. Measured clean: 0 console errors, 0 contrast fails,
top band and rail geometry, Sun/Moon, tutorial logo.
MAJOR, app: ARC-01 2 or 3 primaries on queue, cover sheet and Settings; ARC-02 the queue detail card has 7 buttons
in ragged rows (max 4); ARC-03 selected org chips are solid blue (blue is for the main action; the selected state
is Face fill + FaceInk bold + 2 px Ink outline); ARC-04 at 390 px the Processes and roster tables collapse
(overlapping headers, 18x36 inputs); ARC-05 the Privacy Act checkbox error shows only in a toast; ARC-06 the
template review page is blank when standalone, with no recovery text; ARC-07 106 inline styles, 49 off-grid
spacing values.
MINOR: ARC-08 empty search gives no next step and keeps a stale detail card; ARC-09 chip tones (pending in the
progress teal, "Ready for Closeout" green; Return yellow near the Your-Turn yellow in Dark); ARC-10 Guided Setup
shows Finish & Save as primary next to Next on steps 1 to 3, and 8 solid red Remove buttons in the roster;
ARC-11 (shell) the tour card covers the buttons it explains.
Fix PR: not started (read-only attach). REC: one archon PR for ARC-01, 03, 05, 06, 09; ARC-02 and ARC-04 need a
layout decision.

## Fix PR status (2026-12-09)

| Repo | PR | State |
|---|---|---|
| kit (this PR) | #486 | Report + 3 shell fixes. Checks green. Lane B. |
| kit | #488 | `app-ui` skill tuned with the audit lessons. Eval run not done (blocked); Lane B. |
| schima | #124 (replaces #123) | SCH-01..05, 12, paste rebuilt. Reviewed. Lane B. |
| ion | #300 (to be replaced) | 9 items + review fixes ready; the PNG-free one-commit branch waits on a permission step. |
| kanon | none | Waits for kanon #413 and #414 (Administrator decision). |
| anax, archon | none | Audited; fix PRs not started. |

## Ranked fix list

| Rank | Item | Where | State |
|---|---|---|---|
| 1 | SH-01 rail status cut off | Shell | Fixed (this PR) |
| 2 | KAN-01 seed rows shown as live data on a failed load | kanon | Blocked by kanon #413, #414 |
| 3 | ION-06 horizontal overflow at 390 px | ion | Fix PR |
| 4 | ION-21 `example.invalid` hosts (hard rule 4) | ion | Fix PR |
| 5 | Wrong chip tones (ION-08, KAN-03, KAN-06) | ion, kanon | ion: fix PR; kanon: blocked |
| 6 | Contrast below AA (KAN-04, SCH-12) | kanon, schima | schima: fix PR; kanon: blocked |
| 7 | Text and targets too small (SCH-03, SCH-04, SCH-05) | schima | Fix PR |
| 8 | 2 primaries per screen (ION-04, SCH-01, SCH-02) | ion, schima | Fix PR |
| 9 | Misleading empty states (ION-09, ION-17), error only in toast (ION-02), rail status (ION-03) | ion | Fix PR |
| 10 | SH-02 tutorial hint green | Shell | Fixed (this PR) |

## Needs a decision (not fixed; design calls or guard paths)

1. Duplicate actions (KAN-05, SCH-07): which view keeps each action. REC: keep setup in Settings; keep each
   import or download on the step where the user needs it.
2. Emoji in schima job-card buttons (SCH-06): REC: replace with the shell's SVG icon set in one schima PR.
3. A 5-step type scale and a status-to-tone helper in the shell: a kit release proposal; changes the UI standard.
4. Segmented-control edge (SH-04) and the stacked-rail height at 390 px (SCH-15, ION-18): needs a preview.
5. `.claude/skills/app-ui/SKILL.md` is a guard path: no change made. REC: add "status chips: open/needs review
   = warn tone, never the Your-Turn yellow" to its rules, on the Administrator's request.
6. Screenshots and the content check: `docs/standards/ui-before-after.md` says to commit before/after PNGs under
   `docs/pr-shots/`, but the DoD-tier content check counts each PNG as an "unscanned file type" finding, and
   app `.check` files have no skip line for them. Every DoD app PR that follows the standard fails. Request: change
   the standard so screenshots are not committed in app repos (for example, attach them to the kit audit or to the
   PR text only). A `.check` skip line is an exemption and is not proposed.
