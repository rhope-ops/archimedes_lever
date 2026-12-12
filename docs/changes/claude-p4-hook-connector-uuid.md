PATCH
Content-check hook: the PreToolUse matcher now also matches claude.ai connector tools in cloud sessions, named `mcp__<uuid>__<tool>` or `mcp__claude_ai_<Name>__<tool>` (Gmail, Google Docs, Drive, Sheets, Calendar, Claude Docs). Before, their calls were not scanned. `check_blocks.py` OUTBOUND gets 3 sample names, so a later narrower matcher fails the check. A tightening: it weakens no guard and widens no access.
Note: the Gmail recipient exception covers only `mcp__Gmail__` names, so a uuid-form Gmail send with an address in `to` is blocked (fail closed).
Projects: run the sync.
