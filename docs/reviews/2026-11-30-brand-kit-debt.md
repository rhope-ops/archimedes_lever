# Brand kit checklist: fleet debt (2026-11-30)

New checklist line in `.claude/skills/deliver/SKILL.md` "Project identity" (the Administrator, 2026-11-30): every project has
(1) a social preview card in Settings and at the top of README.md, (2) a description, (3) the Fulcrum mark, (4) the USAF mark,
(5) PNG at 512 and 1024 plus the small-size mark, (6) app tiles: blue default, cream light, ink dark, at 16–512 px. Changed the same day: blue for the default and dark mode, cream for light mode, no ink tile.

Defect it names: brand items were made per session and drifted (a renamed project kept its old card; the kit card shows Core without σ).

Measured 2026-11-30 ~11:45 America/Chicago from shallow clones of the public repos (README line 1, `git ls-files`),
the Drive search for `*-social-preview*` and `*-fulcrum*`, and the Logo Studies canvas (standard v2.13).
Private repos (icf-source, sofos-source) could not be read: "?".

| Repo | 1 card + README | 2 description | 3 Fulcrum | 4 USAF | 5 PNG + small | 6 tiles (3) | Fix |
|---|---|---|---|---|---|---|---|
| kanon | yes | ? (About not checked) | yes | yes | yes | 2 of 3 (no cream) | cream tile |
| ion | yes | ? | yes | yes | yes | 2 of 3 | cream tile |
| anax | yes | ? | yes | yes | yes | 2 of 3 | cream tile |
| icf-source | Drive card yes; README ? | ? | yes | yes | ? | 2 of 3 (merged #293) | cream tile; read repo |
| sofos-source | Drive card yes; README ? | ? | yes (ε) | yes | ? | ? | read repo |
| schima | yes | ? | yes | yes | 512 yes, 1024 ? | 2 of 3 | cream tile; 1024 PNG |
| archimedes_lever (kit) | yes | yes | Core mark is stale (no σ) | n/a | n/a | n/a (no app) | rebuild docs/assets/core-mark.svg and the card |

Fix plan: the cream tile waits on two Administrator answers (letter colour on cream; which tile fills the manifest's
`logo` / `logoDark` slots), then one pull request per app repo. The kit Core mark is rebuilt in the logo pass.
Tile file names differ per repo (`90161Z-app-*`, `logo-33-332z-app-*`, `rho-app-*`, `sigma-app-*`): align in the same pass.
