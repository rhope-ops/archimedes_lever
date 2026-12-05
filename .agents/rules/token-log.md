---
trigger: always_on
description: Log the token use of each turn to the private usage log (Gemini has no automatic hook).
---

# Token log (Antigravity)

At the end of each turn that did work in a git repo, run this one command. Use the kit checkout (`archimedes_lever`) in the workspace for the script path:

```
TOKEN_LOG_REPO=https://github.com/rhope-ops/logs python3 <kit>/scripts/token_log.py --push-turn <repo folder> <conversation id> <turn number> <model id> <input characters> <output characters>
```

- `<model id>`: the exact model of the turn, for example `gemini-4-neon` or `gemini-4-hydrogen`. Never only `gemini`.
- `<input characters>` and `<output characters>`: the visible characters of the turn. The script divides them by 4, so the rows are estimates.
- If the command fails, say so in one line and go on. Never change the command to get past a block.
