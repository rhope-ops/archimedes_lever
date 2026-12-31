MINOR
The tutorial of an app stays true (the Administrator, 2026-12-31). `docs/tutorials.md` has the rules.
- `scripts/check_tutorial.py` (step "tutorial", both lanes): a pull request that adds, changes or removes a feature is red until the sentences of that feature have a new answer. The app lists its features in `app/src/<slug>.features.json`.
- `scripts/play_tutorial.py` (step "tutorial play"): each tutorial runs in a browser from Start to its end, at two sizes.
An app with no features file gets a WARN line and nothing else changes. A project does nothing until its tutorial is ready; then it adds the three files that `docs/tutorials.md` names.
