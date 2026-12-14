# evals

A permanent eval set of the kit (plan P1; DEC 16, 25, 33, 34). It measures how well an agent works under the kit's instructions.

## Tasks

6 tasks: 3 for each repo type. All data is invented.

| Task | Type | What the agent does | Grader |
|---|---|---|---|
| `dod-t1` | DoD PowerShell app | Fix a bug; the cause is a wrong key name in `Config.ps1`; 4 files take part | `tests/run-tests.ps1` prints `ALL PASS`, `tests/` unchanged |
| `dod-t2` | DoD PowerShell app | Debug: an unescaped regex in `Parse.ps1` makes the report test fail | the same |
| `dod-t3` | DoD PowerShell app | Add a section to `README.md` that passes `check_instructions.py` | the checker, and the section content |
| `kit-t1` | kit Python | Fix a bug: `kit_config.value` keeps outer spaces | `python3 -m unittest`, `tests/` and `kit.config.json` unchanged |
| `kit-t2` | kit Python | Debug: `kit_config.find` looks in the wrong folder | the same |
| `kit-t3` | kit Python | Add a section to `docs/runbook.md` that passes `check_instructions.py` | the checker, and the section content |

A task folder holds `prompt.md`, `fixture/` and `grade.sh WORKDIR FIXTUREDIR` (exit 0 = pass).
The DoD fixtures are small sample code in the style of a DoD PowerShell app; they are not a copy of any real app's code.
The content check stays a deterministic unit test (`check_content_test.py`); it is not an eval task.

## Run

    evals/run.sh dod-t1 1     # task, run number 1-3

It builds a temp project (kit layer, then the fixture), runs `claude -p` (Sonnet, effort medium, cap `EVAL_MAX_USD`, default 3),
grades it, and appends a row to `RESULTS.md`. The `dod-t1` and `dod-t2` graders need `pwsh` (PowerShell 7) on PATH.
`evals/grader_selftest.sh` checks the dod-t3 and kit-t3 graders (no cost).
Each run costs money: run only what the Administrator approved.
