MINOR
`scripts/readme_art.py` makes the README art of one repo in the USAF colours: the banner, the **Open the script** button and the heading marker, light and dark. Each repo holds its own banner data: an app in `docs/assets/readme/banner.json`, the kit in "banners" of `docs/brand/social-cards.json`. The kit README uses the new banner.
Proposal, not made here: `.claude/skills/deliver/identity.md` names the new banner in place of the Fulcrum card, and the blue triangle in place of the red triangle emoji.
`scripts/build_teams_card.py` and `docs/templates/TEAMS_CARD.md` are again the same files as in Anax. `drift.py --locks` shows "differs" for Anax when they are different. It checks the card of an app with the builder that the lock of the app names.
`readme_art.py --status <repo folder>` writes the README line "In testing" from `VERSION` and `go.md`. It fails when the README has no such line. If the line has "script build", the script writes the build of `go.md` there, because the Ion test needs it. `scripts/check.sh` runs the self-test and the check of the kit art.
The texts of the kit README and the Teams card are in ASD-STE100.
A project that has the README art needs its own `docs/assets/readme/banner.json`: `readme_art.py` fails without it. The other changes need no work in a project.
