PATCH
Antigravity token-log rule (`.agents/rules/token-log.md`): require the slash-free UUID tail of Conversation ID (`token_log.py` rejects `/`), note the `gemini-unknown` fallback when the host does not expose the exact model id, and document the `~/.config/pii-guard/denylist.txt` prerequisite.
A project must do nothing: the next kit sync copies the updated rule.
