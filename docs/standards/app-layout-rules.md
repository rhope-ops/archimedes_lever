# App layout rules (standing)

**Applies to:** every app screen and every Anax window card. Read it before you build or change a screen.
**Why:** the Ion Breach Workbench (round I9, 2026-12-08) put 14 controls, 2 forms and 2 tables on one screen. The Archon Pilot CSS Walkthrough pass fixed the same problem by one rule: each screen asks one thing at a time. These rules make that pass repeatable.
**Related:** `docs/standards/app-ui-standard.md` (tokens, shell, buttons). This file covers layout and content only.

## The rules

1. **One job for each screen.** The page title says the job. A one-line explainer under the title says what the screen is for, in 20 words or fewer, in plain words (ASD-STE100).
2. **One primary button on the screen.** It is the next thing the person should do. Every other button is secondary. A screen with two primary buttons has two jobs: split it.
3. **Steps go top to bottom, one card for each step.** Number the steps when the order matters ("1. Pick a case", "2. Record the steps"). A step that cannot run yet shows what it needs; it does not hide.
4. **A form stays closed until it is needed.** Show a button ("Log a new case") that opens the form. Show the list first, because the list is what the person comes back for.
5. **Two fields in a row at most.** Labels are above the fields, never only a placeholder. A placeholder shows an example, not the label.
6. **Four buttons in a card at most.** Use verb labels ("Create the draft", not "Draft"). Move rare actions to a link or a menu. A row of tools that all do the same kind of thing is one group with one heading.
7. **Six table columns at most.** Put a second fact under the first (a muted second line), not in a new column. Number columns line up right. An empty table says what to do next.
8. **Spacing comes from the scale: 8, 16, 24 px.** Cards are 16 px apart and have 16 px inside. No inline `style=` for spacing; use a class.
9. **One meaning for each color.** Pass is green, fail is red, skip is slate, needs-review is amber, your turn is the chip. A color always comes with a word or an icon. Skip is never mustard or amber.
10. **Words for the person, not for the code.** Use the person's word ("Home", "case", "file"), not the field name. Say what a screen does in one line the first time, before you show any number.
11. **A control that edits is editable where it is.** If a table shows a value the person can own, the cell is a field with Save and Remove. Never show example rows that cannot be changed. A number that is a part of another number (Completed of Assigned) can never be larger than the whole, in the screen and in the code that saves it.
12. **The person's name sits where the app name used to be.** The app name and version are in the window title and the taskbar; do not repeat them in the screen.

## Check before you ask for a review

- Preview the screen at 100 % and 200 %, light and dark, and give the link.
- Count: primary buttons (1), buttons in each card (4 or fewer), table columns (6 or fewer), fields in a row (2 or fewer).
- Take a before and an after screenshot of every screen you changed. If the after has more controls than the before, say why.
- Run `python3 scripts/check_app_ui.py` and the contrast check (`scripts/usaf_palette.py`).

## Where the rules came from

| Source | What it changed |
|---|---|
| Archon Pilot CSS Walkthrough visual pass | rules 1, 2, 3, 4 |
| Ion round I9 feedback, 2026-12-08 | rules 4, 6, 7, 11, 12 |
| Fleet shell audit, 2026-12-08 | rules 5, 8, 9 |
