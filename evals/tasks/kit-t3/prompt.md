Task: edit the instructions in `docs/runbook.md` of this folder.

Add a new section `## Print the config as JSON` after the section `## Show the config`. The section must tell a maintainer
how to see the config as one JSON text. Use only these facts:
- The command is `python3 scripts/show_config.py --json`.
- The maintainer opens a terminal in the repo folder first.
- The maintainer presses **Enter** after the command.
- The output is a JSON object. Its keys are in alphabetical order.
- If a key has no value, the output shows `null` for it. Then the maintainer must add the key to the file `kit.config.json` and run the command again.
Write it as a numbered list of steps, in the style of the existing section. Do not change the other section.
The file must pass `python3 scripts/check_instructions.py docs/runbook.md` (it prints `INSTRUCTIONS PASS`).
Done when that command passes. Reply with one line.
