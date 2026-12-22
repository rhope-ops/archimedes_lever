MINOR
Agent instructions. Hard rules 1 to 9 do not change. What changed:

- `AGENTS.md`: new Defaults 14 (Proof) and 15 (Code in use). Default 2 no longer names deletion. Default 4 asks for strict ASD-STE100 everywhere, and the `office` tone does not relax it (`instructions` skill). Default 11: no push during a review.
- `reviewer`: a deletion with the reason "unused" and without the Administrator's yes is MAJOR. A check that did not run is NOT RUN.
- `verify`: sections "Tests and pass values" and "Code in use". `verifier`, `audit` and code standard C11 use the same words.
- `round`: the attachments of a round e-mail are read. Steps that repeat another skill are pointers.
- `deliver`: shorter, and equal to AGENTS.md on lanes and reviews. A skipped step or a required check that did not run is NOT RUN in every repo. The `Hand steps:` and `Friction:` lines are gone; `scripts/deliver.py` no longer names them.
- `app-ui`: Title Case for headers, titles and buttons (Anax layout rule 10). `app-ui` and `instructions`: the "Pressure" tables are gone; their rules stay in the steps.
- Kit only: the required checks run on GitHub (Project rule "Where checks run").

What a project must do:

- The sync brings the text. In `ion` and `nomos`, the "Lint" command in AGENTS.md "Commands" starts `pwsh`: name the job `ps51` there as the proof, in the sync pull request.

At the release (`release.md` "Plugin skills"), copy to the plugin: `audit` `full-audit.md` item 3, and `instructions` without the "Pressure" table and with strict ASD-STE100 for text that only explains. They do not wait for the plugin: each rule of the table also stands in the steps of the skill, item 3 only finds, and a fleet repo uses the kit copy. `delegate` waits, because two versions of it would make sessions act in two ways.
