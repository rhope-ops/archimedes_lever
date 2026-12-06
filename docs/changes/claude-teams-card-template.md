MINOR

Add `docs/templates/TEAMS_CARD.md`, `scripts/build_teams_card.py`, and `scripts/build_teams_card_test.py` so any fleet repository can render and verify a ready-to-paste Microsoft Teams pinned post or SharePoint Start Here card aligned with its `README.md` and `VERSION`.

A project must do nothing: fleet repositories can run `python3 <kit>/scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md` on demand.
