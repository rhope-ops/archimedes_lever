# App layout rules (standing)

**Applies to:** every app screen and every Anax installer page card. Read it before you build or change a screen.
**Why:** the Ion Breach Workbench (round I9, 2026-12-08) put 14 controls, 2 forms and 2 tables on one screen. The fleet layout rework (2026-12-09) found the same faults on every app: cramped rows, uneven controls, red links in tables, many blue buttons. These rules and the shared shell classes make the fix repeatable.
**Approved:** the layout direction (the Administrator, 2026-12-09, from the gallery of reworked screens), High Contrast support, a light and dark toggle in every app, and the checks that keep apps on this system (2026-12-10).
**Related:** `docs/standards/app-ui-standard.md` (tokens, shell, buttons, the class catalog in section 10). This file covers layout and content only.

## The rules

1. **One job for each screen.** The page head has the title (24 px), a one-line purpose under it (20 words or fewer, ASD-STE100), and the one primary action on the right (or in the card that it belongs to). On a screen longer than one window, give the page head the class `sticky`.
2. **One primary button on the screen.** It is the next thing the person should do. Count the visible buttons: an open dialog is its own screen, and a form or step that opens later is a state of its own. A screen with two primary buttons has two jobs: split it.
   - **Save and Add are quiet buttons** (`.btn`), unless one of them is the one next step of the screen (for example Save on a settings screen).
   - **Delete and Remove are quiet:** an icon button or a quiet button (`.btn-dangerline` when the word must stand out). A red filled button (`.btn-danger`) is only for the confirm step.
3. **Steps go top to bottom, one card for each step.** Number the steps when the order matters ("1. Pick a case", "2. Record the steps"). A step that cannot run yet shows what it needs; it does not hide. In a dialog, show the steps with `.steps`.
4. **A form stays closed until it is needed.** Show a button ("Log a new case") that opens the form. Show the list first, because the list is what the person comes back for.
5. **Fields: the label is above the field.** A placeholder shows an example, never the label. Fields are 40 px high. Put two fields in a row at most (`.form-grid`, `.field-row`). The controls in one row have the same height and the same top edge.
   - **Exception: an editable list row** (`.edit-row`) can hold more than 2 fields. Each field keeps its label above it, and the row buttons have the field height.
6. **Four buttons in a card at most.** A segmented control, a menu, a table and the row buttons each count as one tool. Use verb labels ("Create the draft", not "Draft"). Put rare tools (Columns, Export, Import) in a "More" menu (`.menu`), so that a toolbar never wraps onto a second line.
7. **Tables: six columns at most.** The name is bold, with its second fact as a muted line under it (`.cell-main`, `.cell-sub`), not in a new column. Number columns line up right. The text and the row buttons share one centre line.
   - **Row actions:** 2 at most, in `.row-actions` inside `td.col-actions`. Both are quiet buttons of the same width. More actions go in the side panel or in an `.action-list`. A finished row shows a chip or `.row-done` in the same place, never a bare word or a red link.
   - An icon-only button has an `aria-label` and a visible `title` tooltip.
   - A selected row has the class `is-selected` (or `aria-selected="true"`). It has the same look in every list.
8. **Type and spacing come from the scale.** Font sizes: 12 px (notes, table heads, counts), 14 px (body text, controls, labels), 16 px (card and dialog titles), 24 px (page title), 32 px (one key number). Spacing: 8, 16, 24 px. No inline `style=` for spacing; use a class. Never put a card in a card: group the parts of a card with space and `.card-section`.
9. **One meaning for each color.** Pass is green, fail is red, skip is slate, needs-review is amber, running is info (teal), your turn is the chip. A status chip is `.chip` with a tone class (`chip-ok`, `chip-warn`, `chip-bad`, `chip-neutral`, `chip-info`, `chip-skip`). Needs review, pending and due are amber. A color always comes with a word or an icon. Skip is never mustard or amber.
10. **Words for the person, not for the code.** Use the person's word ("Home", "case", "file"), not the field name. Write every heading, label, button, chip and nav item in sentence case ("Replay tutorial", "Needs review"); names keep their capitals (SharePoint, Power Automate). Show dates as "05 Dec 2026" (ISO dates only in file names and exports).
11. **A control that edits is editable where it is.** If a table shows a value the person can own, the cell is a field with Save and Remove. Never show example rows that cannot be changed. A number that is a part of another number (Completed of Assigned) can never be larger than the whole, in the screen and in the code that saves it.
12. **The person's name sits where the app name used to be.** The app name and version are in the window title and the taskbar; do not repeat them in the screen.
13. **Key numbers go in one stat strip** (`.stats`): the number (32 px) over its label (14 px). A stat that the person can select is a button that filters the list or opens the screen.
14. **The side panel shows the selected item.** Use `.split` (70/30): the list on the left, the panel on the right. The panel is a plain column (no card box) that never scrolls inside itself; its facts are a `.panel-facts` list. At 720 px the panel moves above the list. Do not show developer data (ETag, internal IDs).
15. **Sections fold on a busy screen.** On a screen with 2 or more sections, each main section card gets `data-collapse="<app>.<screen>.<section>"` and a `.card-head` that holds its `.card-title`. Put a count in the title as `<span class="collapse-count">12</span>`. All sections are open at first; the shell keeps the state. After you draw cards from a script, call `window.ShellCollapse.init(container)`.
16. **Undo, not confirm, for a removal that the page can undo.** Remove the row at once and call `ShellQol.undo('Site removed.', restore, commit)`; send the change to the bridge only in `commit`. Keep a confirm dialog only for an action that cannot be undone (uninstall, close out, send, delete a file).
17. **Every list has its states.** Empty, loading and error states say what happened and the next step, in plain words. While a list loads, show `.skeleton-rows`. No scroll area cuts a row in half: let lists grow; a dialog body grows to 70 % of the window before it scrolls.
18. **High Contrast keeps every state visible.** In Windows contrast themes (forced colors) the system replaces the colors, so a state must also have a shape: a selected row has an outline and a thick left edge, a switch and a progress bar have a border, a selected option has a thicker edge and an underline. Use the shell classes and roles (`role="switch"`, `role="progressbar"`); they have these rules.
19. **Every app has light and dark.** The rail Sun/Moon button and the Settings "Color theme" control (System, Light, Dark) are in every app. Check every screen in both themes.
20. **Check at the two laptop widths.** The apps never run on a phone. The smallest window is half of a 13-inch laptop screen: check 1440 x 900 and 720 x 900.

## Check before you ask for a review

- Put the line `ui-system: 2` in the app's `.check` when the app is on this system, then rebuild the page: the build marks `<html data-ui-system="2">`, the shell's layout rules apply, and the checks below fail on a finding. Without the line the app keeps its earlier look and the checks warn.
- Run `python3 scripts/anax_stub.py ui` (it runs the Anax copies of `check_app_layout.py`, `check_app_ui.py` and `check_app_playwright.py`). The layout check opens every screen at 1440 and 720 px, in light, dark and forced colors, and fails on overflow, uneven rows, row buttons of different widths, row text off the button centre line, fields without a visible label, more than one primary button, and High Contrast states without a shape. Give the path of its `layout-snapshot.json` in the review.
- Read the `check_app_ui.py` lines of that run (UI-21 type scale, UI-22 inline spacing, UI-23 primary per screen, UI-24 labels, UI-25 chip tones, UI-26 buttons per card) and the contrast check (`scripts/usaf_palette.py`).
- Count: primary buttons (1 per screen), buttons in each card (4 or fewer), table columns (6 or fewer), fields in a row (2 or fewer, an editable list row excepted).
- Take a before and an after screenshot of every screen you changed, in light and dark. If the after has more controls than the before, say why.

## Where the rules came from

| Source | What it changed |
|---|---|
| Archon Pilot CSS Walkthrough visual pass | rules 1, 2, 3, 4 |
| Ion round I9 feedback, 2026-12-08 | rules 4, 6, 7, 11, 12 |
| Fleet shell audit, 2026-12-08 | rules 5, 8, 9 |
| Fleet layout rework, 2026-12-09 (the Administrator approved the direction) | rules 1, 2, 5, 6, 7, 8, 10, 13, 14, 15, 17, 20 |
| Rework rounds 2 and 3, 2026-12-09 | rules 7, 10, 15, 16, 17 |
| The Administrator, 2026-12-10: High Contrast support, a light and dark toggle everywhere, the enforcement checks | rules 18, 19; `check_app_layout.py`, UI-21..UI-26 |
