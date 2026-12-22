MINOR
Agent instructions. Hard rules 1 to 9 do not change. What changed:

- `AGENTS.md`: new Defaults 14 (Proof) and 15 (Code in use). Default 2 no longer names deletion. Default 4 asks for ASD-STE100 in steps and code comments only. Default 11: no push during a review.
- `reviewer`: tries the most important test on the old code; a test that stays green is MAJOR. A deletion with the reason "unused" and without the Administrator's yes is MAJOR. A check that did not run is NOT RUN.
- `verify`: sections "Tests and pass values" and "Code in use". `verifier`, `audit` and code standard C11 use the same words.
- `round`: section "Pass values" (two written answers for each test row). The attachments of a round e-mail are read. Steps that repeat another skill are pointers.
- `deliver`: shorter, and equal to AGENTS.md on lanes and reviews. A skipped step or a required check that did not run is NOT RUN in every repo. The `Hand steps:` and `Friction:` lines are gone; `scripts/deliver.py` no longer names them.
- `app-ui`: Title Case for headers, titles and buttons (Anax layout rule 10). `app-ui` and `instructions`: the "Pressure" tables are gone; their rules stay in the steps.
- Kit only: the required checks run on GitHub (Project rule "Where checks run").

What a project must do:

- Nothing in its files: the sync brings the text. In the next round, write the two answers for each test row in the pull request.
