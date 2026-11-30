# Logo pass plan (approved 2026-11-30)

Approval: Administrator message, 2026-11-30, "yes to all your recommendations" (items 1–5 and the cream tile mapping).
Scope: the kit brand files, the Logo Studies canvas, Google Drive › Logos, and the app tile files in the 6 app repos.

Decisions in this plan:
- Cream tile: ink letter #15171D on cream #F3EEE4. Manifest `logo` = cream tile (light mode), `logoDark` = blue tile (dark mode); Anax keeps 2 slots; no ink tile (the Administrator, 2026-11-30).
- Item 1 scope (drift noted to the Administrator): the script derives every version from each hand-drawn Fulcrum master; it does not redraw masters from geometry.

| Step | Work | Lane | Proof |
|---|---|---|---|
| 1 | `scripts/marks.py` + `docs/brand/marks/<letter>/`: masters in, USAF, one colour (black, white), small (Fulcrum, USAF), app tiles (blue: default and dark mode; cream: light mode), PNG 16–1024 out; `--check` fails when an output is stale | B | Outputs match the approved canvas files (pixel diff); self-test |
| 2 | Cream tiles and one tile file name per app repo (`<letter>-app-{blue,cream,ink}`), manifest slots as above | B, one PR per repo | Render in the repo; checks green |
| 3 | Drive › Logos: one folder per project, names `<letter>-<palette>[-notext][-<size>]`, old files to Superseded; Core with σ | data write (approved) | Drive listing before and after |
| 4 | Logo Studies: one status block per mark board | canvas | Board text |
| 5 | Logo Experiments: one index note per page naming the chosen version | canvas | Notes |

Models: main session (Opus) for steps 1 and 4–5; fresh `reviewer` per PR. Agents: 1 reviewer per PR (up to 7). Estimate: 6–8 hours.
