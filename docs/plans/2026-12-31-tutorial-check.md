# Plan: a tutorial that is wrong stops the pull request (2026-12-31)

Status: in work

Problem: Archon 20 got the official address of 41 forms. Its tutorial still told people to save the PDF by hand. No check compared the two. The Administrator, 2026-12-31: tutorials for each app, "checked every time feature is updated/created/removed/etc. so the tutorial is always CORRECT".

Designs, simplest first:

1. Play each tutorial in a browser. It finds a control that moved, changed its name or is gone. It does not find the fault above: the button stayed the same, only the addresses in the data changed.
2. Design 1, and a list of the features of the app with a fingerprint of their code and data.
3. A documentation tool. Doc Detective plays steps, as design 1 does. Swimm ties text to code, but it is a paid cloud service.

Choice: 2. Playwright does the browser part; it is in each app. The rules for an app are in `docs/tutorials.md`.

- `scripts/check_tutorial.py` cuts the shipped app into parts: each control of the built page, each function, each bridge route, each key of a data file. The app names its features with some controls, routes and data. The check follows the calls three levels down, and gives each part to its features. All other code is the entry "shared". So no part is outside.
- Created: a control or a route in no feature is red. Changed: an entry with a new fingerprint is red until `--read <feature> --note` has an answer. Removed or renamed: an entry that finds nothing is red, and so is a name in bold that the app does not have.
- A feature with no step has a reason. Only its visible controls count, so a new button asks again.
- The texts are data (`<slug>.tutorial.json`), so the check reads each variant without a browser. The fingerprint has the sentences too, and the texts of the screen. The older tour in the manifest counts too.
- `scripts/play_tutorial.py` does each step with the mouse and the keyboard on the built page, at two sizes.

What can go wrong:

- A machine cannot read for truth. The change stops until somebody reads the sentences and answers, and the review reads the answer. A careless answer passes.
- Too many stops make people answer without reading. Replay on the last 39 merges of Archon with 18 features: 22 changed app code, all 22 stop, with 6 or 7 entries to read on average. The change of the addresses stops at "get the blank PDF of a form".
- Invented data can get old, and the browser then takes the old way. The data comes from the shipped files where it can.
- A comment mark inside a text cut away real code in the first try. Only a comment on its own lines goes out now.
- A new way to make the fingerprint makes each entry red one time. `METHOD` in the script has its number.
- An app with no `features.json` gets a WARN line, so a kit release turns no app red. When main has the file, a branch without it is red.
- No browser on a computer is a SKIP line there. In GitHub's `local-checks`, a skipped browser test is red (`CHECK_PLAYWRIGHT_REQUIRED`).

Review of the plan: one fresh review, 12 findings. Review of the code: one fresh review, 15 findings. The corrections are in this text and in the scripts.

Test: `--test` of each script: 31 changes of an invented app, and 10 pages in a browser. Then Archon before and after Round R20.

Order: the scripts; Archon; then Anax, Kanon, Ion and Schima, each in its next version.
