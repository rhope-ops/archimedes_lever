MINOR
UI move to Anax (kit v2.2.0 with engine-v88), step 3a: 2 flags so a copy locked from Anax checks the app. scripts/usaf_palette.py --app-root DIR scans DIR for fulcrum references (the tokens stay next to the script); scripts/tile_check.py --tiles FILE checks against that tiles.json. Default behaviour is unchanged. Plan: docs/plans/2026-12-17-ui-move-locked-checks.md (cleared by fresh review). The check.sh wiring follows in a later PR.
What a project must do: nothing now. Anax item 5 copies these kit versions into Anax (engine-v88).
