# data-change: fleet rules (override the account skill)

Fleet-specific rules taken out of the account `SKILL.md`, word for word where possible. Where they differ, this file wins.

- Intro: AGENTS.md "True reports and approval" points here.
- Production: the targets listed in AGENTS.md "Commands" under "Production data". If that line is missing or says "not set yet", treat every target as production.
- Costly read, step 2: the limit is the one in AGENTS.md "Project rules". A SharePoint list over 5,000 items: read it in pages with a filter on an indexed column; do not read it whole.
- Write, step 3: the fresh review is the one AGENTS.md "Fresh review" requires for a data write (lane B). On production: wait for the Administrator's approval of this change ("the user" in the account skill means the Administrator).
- Report: the time zone is the one in AGENTS.md.
