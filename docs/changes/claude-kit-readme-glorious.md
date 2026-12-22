MINOR
`scripts/readme_art.py` builds the README art of the kit and of each app in the USAF colours: banner, **Open the script** button and heading marker, light and dark. `docs/brand/social-cards.json` gets a part "banners" with the name, label and line of each banner. The kit README uses the new banner.
Proposal, not made here: `.claude/skills/deliver/identity.md` names the new banner in place of the Fulcrum card, and the drawn blue triangle in place of the red triangle emoji.
`scripts/build_teams_card.py` and `docs/templates/TEAMS_CARD.md` are again the same files as in Anax. `drift.py --locks` shows "differs" for Anax when they are not, and checks the card of an app with the builder that its lock pins.
`readme_art.py --status <repo folder>` writes the README line "In testing" from `VERSION` and `go.md`. It fails when the README has no such line. A line that has "script build" keeps it, with the build of `go.md` (the Ion test asks for it). `scripts/check.sh` runs the self-test and the check of the kit art.
A project must do nothing.
