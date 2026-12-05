---
trigger: always_on
description: Log the token use of each turn to the private usage log (Gemini has no automatic hook).
---

# Token log (Antigravity)

At the end of each turn that did work in a git repo, run this one command. Use the kit checkout (`archimedes_lever`) in the workspace for the script path:

```
TOKEN_LOG_REPO=https://github.com/rhope-ops/logs python3 <kit>/scripts/token_log.py --push-turn <repo folder> <conversation uuid> <turn number> <model id> <input characters> <output characters>
```

- `<conversation uuid>`: only the UUID tail of the Conversation ID, with no `/` (`token_log.py` rejects slashes).
- `<model id>`: the exact model of the turn, for example `gemini-4-neon` or `gemini-4-hydrogen`. Find it in this order: your system prompt or model metadata, then the model name the person chose in the Antigravity model picker, as said in the conversation. Write it in lowercase with hyphens and no spaces ("Gemini 4 Neon" becomes `gemini-4-neon`). Use `gemini-unknown` only when none of these names it. Never only `gemini`.
- `<input characters>`: the characters of all input the model read in this turn, not only the person's message. Add the system prompt and rules, the whole conversation so far, and every file content, tool output and search result in the context. The model reads the full context again on each call, so add it once for each model call of the turn. When you cannot count exactly, estimate it and round up.
- `<output characters>`: the characters of all output of the turn: replies, thinking, tool calls and code written. The script divides both counts by 4, so the rows are estimates.
- Prerequisite: `~/.config/pii-guard/denylist.txt` must exist for repos with `.check`; if missing, download `pii-guard-denylist.txt` from Drive to `~/.config/pii-guard/denylist.txt` (`chmod 600`) without printing it.
- If the command fails, say so in one line and go on. Never change the command to get past a block.
