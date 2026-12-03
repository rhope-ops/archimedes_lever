# The settings of `.check` and `.check.state.json`

To check a `.check` file, run `python3 scripts/check_settings.py --validate-config [FOLDER]`. It reads every key
group and prints `CONFIG PASS` or one `CONFIG FAIL` line for each error.

This page lists every key of `.check` and every part of `.check.state.json`. It was made by reading
`scripts/check_settings.py` and the scripts that read the keys. Each reader has a `file:line` mark. The line numbers
are those of the kit at commit `fe62213`; a later split of a script can move them.

## The three files

| File | Who writes it | Who reads it |
|---|---|---|
| `.check` | A person (on the Administrator's request) | The scripts in the tables below |
| `.check.state.json` | Tools only (sorted keys, indent 1) | `scripts/check_settings.py:359` (`load_state`) |
| `.check.lock` | `scripts/sync_baseline.py` | `scripts/check_lock.py` (not part of this page) |

A `.check` line is `key: value`. A line that starts with `#` is a comment. A line with no known key is an allowed
string for the content check. A key marked "many" can be on more than one line. A key that is not marked "many" on two
lines raises an error (`scripts/check_settings.py:159`, `collect`). A key in capital letters raises an error.

## Keys of the content check

The content check reads these lines (`scripts/check_content_scan.py:221`, `load_allow`).

| Key | Values | Default | Read by | Example |
|---|---|---|---|---|
| `<exact string>` (many) | any text | none | `scripts/check_content_scan.py:347` | `docs.example.org` |
| `skip: <glob>` (many) | a path or glob | none | `scripts/check_content_scan.py:283` (`skipped`) | `skip: ref/**` |
| `block: <glob>` (many) | a path or glob | none | `scripts/check_content_scan.py:288` (`blocked`) | `block: *.xlsx` |
| `profile: dod` | `dod` only; other forms fail the scan | minimum tier | `scripts/check_content_scan.py:190` (`profile_of`) | `profile: dod` |
| `denylist: warn` | `warn` only | a missing name denylist fails | `scripts/check_content_scan.py:204` (`warn_mode`); `scripts/first_use_check.py:95` | `denylist: warn` |
| `content-max-bytes: <n>` | a number from 2000000 to 50000000 | 2000000 | `scripts/check_content_scan.py:154` (`max_bytes_of`) | `content-max-bytes: 5000000` |

Notes:

- `denylist: warn` has no effect when `profile: dod` is on (`scripts/check_content.py:32`).
- A value of `content-max-bytes` below 2000000 or above 50000000 is ignored (`scripts/check_content_scan.py:168`).
- The old file name `.pii-guard` is still read when `.check` is absent (`scripts/check_content_scan.py:221`). If both exist, the scan fails.

## Keys of the project features

| Key | Values | Default | Read by | Example |
|---|---|---|---|---|
| `fleet: on` | `on` | off | `scripts/check.sh:369`; `scripts/fleet_harvest.py:56` | `fleet: on` |
| `readme-scripts: <N>` | whole number, 1 or more | off (no line: the check skips) | `scripts/check.sh` (5e); `scripts/readme_script_check.py`, function `read_settings` | `readme-scripts: 1` |
| `dod-security: on\|off` | `on` or `off` | `off` | `scripts/build_site.py`, function `dod_security` (see the note below) | `dod-security: on` |
| `preset: dod` | `dod` only; any other value fails | none | `scripts/check_content_scan.py`, function `expand_preset` (see the note below) | `preset: dod` |

Note on `dod-security`: the key is new in the plan `docs/reviews/2026-11-23-fleet-v2-plan.md` (DEC 4). Its one
reader is `scripts/build_site.py` (`dod_security`). Two tools use it: a page the kit builds gets a
Content-Security-Policy and a no-referrer meta tag, and `scripts/sync_baseline.py` adds the DoD group
(`DOD_FILES`: `SECURITY.md`, `.github/dependabot.yml`, `.github/workflows/security.yml`) when the project has no
copy. A copy that is byte-identical to an earlier kit version is replaced; a copy the project changed is kept, and the
sync prints a line that names it. The group is never in the kit lock. ICF-Source keeps the key off.

Note on `preset`: `preset: dod` stands for the four lines `profile: dod`, `dod-security: on`, `nipr-safe: on` and
the SharePoint host of the DoD tenant (an allowed host), so a DoD project needs one line. `expand_preset` is the one place that expands it,
and each reader of `.check` calls it before it parses a line. An explicit line wins: a tier line, `dod-security:` or
`nipr-safe:` in the file stops the preset from adding that key (`preset: dod` then `dod-security: off` turns it off).
A key the file repeats itself still fails. An unknown name, a misspelt line (`preset dod`) or a second preset line
fails closed (the content check reads it as an unknown tier line; `dod_security` and `nipr_safe` raise ValueError).

## Keys of the code standard

`check_settings.code_settings` (`scripts/check_settings.py`) reads these lines. The one reader of the settings is
`code_standard.load` (`scripts/code_standard.py`). References name functions, not line numbers, so they stay true
when the files change. A `code-` change needs a row in `docs/DECISIONS.md` that names `.check`.

| Key | Values | Default | What it does | Example |
|---|---|---|---|---|
| `code-max-file-lines` | whole number, 1 or more | 600 | Longest source file (`code_standard.file_rules`) | `code-max-file-lines: 450` |
| `code-max-function-lines` | whole number, 1 or more | 60 | Longest function (`code_standard.function_rules`) | `code-max-function-lines: 40` |
| `code-max-line-chars` | whole number, 1 or more | off (no line) | Longest line; a project gate or `code-strict-gate: on` enforces it | `code-max-line-chars: 200` |
| `code-include` (many) | glob | `*` | Files that count (`code_standard.tracked_files`) | `code-include: scripts/**` |
| `code-exclude` (many) | glob | none | Files that do not count (`code_standard.tracked_files`) | `code-exclude: ref/**` |
| `code-generated` (many) | glob | none | Files that need a GENERATED banner (`code_standard.is_generated_ok`) | `code-generated: dist/**` |
| `code-c1-safety` | `on`, `off`, `strict` | `off` | Safety label rule (`code_standard.safety_ok`); `strict` needs a project gate or `code-strict-gate: on` | `code-c1-safety: on` |
| `code-c2` | `full`, `lean` | `lean` | Function docs rule (`code_standard.docs_missing`) | `code-c2: full` |
| `code-strict-gate` | `on`, `off` | `off` | Turns on the kit's strict rules, built into `scripts/code_standard.py` (`docs/code-standard.md` "The strict gate"); a project's own `scripts/code_standard_gate.py` takes its place | `code-strict-gate: on` |

The defaults are in `check_settings.CODE_DEFAULTS` and `check_settings.OPT_IN_CAPS` (`scripts/check_settings.py`).
An unknown `code-` key raises an error: a typo cannot relax a limit.

## Keys of the audit

`scripts/check_settings.py:293` (`audit_settings`) reads these lines. The reader of the settings is
`scripts/bloat_check.py:104` (`audit_config`). The defaults are in `scripts/check_settings.py:69` (`AUDIT_DEFAULTS`).

| Key | Values | Default | Read by | Example |
|---|---|---|---|---|
| `audit-every-days` | whole number, 1 or more | 14 | `scripts/bloat_check.py:211` | `audit-every-days: 30` |
| `audit-every-commits` | whole number, 1 or more | 300 | `scripts/bloat_check.py:211` | `audit-every-commits: 500` |
| `audit-ignore` (many) | glob | none | `scripts/bloat_check.py:107` (`ignored`) | `audit-ignore: ref/**` |
| `audit-duplicate-ignore` (many) | glob | none | `scripts/bloat_check.py:120` | `audit-duplicate-ignore: docs/templates/**` |
| `audit-start-read` (many) | path | none | `scripts/bloat_check.py` (`start_read`) | `audit-start-read: docs/map.md` |
| `audit-third-party` (many) | glob of a skill folder or agent file | none | `scripts/bloat_check.py` (third-party census) | `audit-third-party: .claude/skills/pack` |
| `audit-instructions` (many) | glob | none | `scripts/check_instructions.py:123`; `scripts/check.sh:375` | `audit-instructions: README.md` |
| `audit-budget-<name>` | whole number, 0 or more | see the next table | `scripts/bloat_check.py` (budgets) | `audit-budget-handoff_lines: 30` |

Budget names and defaults (`scripts/check_settings.py:69`):

| Name | Default | Kit cap (a project can lower it, never raise it) |
|---|---|---|
| `session_load_tokens` | 5500 | yes |
| `session_load_warn_tokens` | 5000 | yes |
| `rules_file_lines` | 200 | yes |
| `third_party_tokens` | 1500 | yes |
| `handoff_lines` | 40 | no |
| `file_kb` | 500 | no |
| `duplicate_lines` | 20 | no |
| `rules` | 28 | no |
| `project_rules` | 15 | no |

The kit caps are in `scripts/check_settings.py:76` (`KIT_CAPS`). A value above a kit cap raises an error
(`scripts/check_settings.py:309`).

## Parts of `.check.state.json`

The parts are `code_standard`, `audit` and `timings` (`scripts/check_settings.py:87`). Each part must be a JSON
object. The file is written by `save_part` (`scripts/check_settings.py:385`).

| Part | Shape | Written by | Read by |
|---|---|---|---|
| `code_standard` | `{"debt": {<kind>: {<file>: <value>}}}` | `scripts/code_standard.py:477` (`--init`, `--update` and `--adopt`) | `scripts/code_standard.py:471` |
| `audit` | `{"last_audit": {"date": "YYYY-MM-DD", "commit": "<sha>", "report": "<path>"}}` | The full audit (`.claude/skills/audit/SKILL.md`) | `scripts/bloat_check.py:198` |
| `timings` | `{"<name>": {"cmd": "<command>", "seconds": <number>, "max_slowdown": <number>, "steps": {...}}}` | `scripts/bloat_check.py:319` (`--record`) | `scripts/bloat_check.py:237` |

Notes:

- A part that is not in the file means "not set". A repo with no `code_standard` part has not adopted the code standard.
- `max_slowdown` defaults to 0.25 (`scripts/bloat_check.py:244`).
- `scripts/check_settings.py --migrate` moves the old files `.code-standard.json`, `.bloat-audit.json` and `.pii-guard` into this layout.
