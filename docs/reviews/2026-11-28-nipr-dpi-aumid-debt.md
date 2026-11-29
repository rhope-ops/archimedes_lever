# Fleet debt: DEC-NIPR DPI and AppUserModelID P/Invoke allowance (2026-11-28)

The change: `scripts/nipr_guard.py` and `AGENTS.md` ("IMMUTABLE NIPR code safety") allow single-line `Add-Type -Namespace (Rade|Kanon|Ion|Schima) -Name (Dpi|Aumid) -MemberDefinition` P/Invoke declarations for `user32.dll` DPI awareness (`GetThreadDpiAwarenessContext`, `GetAwarenessFromDpiAwarenessContext`, `SetThreadDpiAwarenessContext`, `GetDpiForSystem`, `SetProcessDPIAware`) and `shell32.dll` `SetCurrentProcessExplicitAppUserModelID`. All other inline C# / `csc.exe` remains forbidden.

| Repo | Fails today | Fix plan |
|---|---|---|
| archimedes_lever (kit) | 0 | none |
| Every fleet repo | 0 (loosens NIPR-2 only for these two UI P/Invoke calls) | sync via kit release |

rule-conflict-check: 48e123c2f0e7
debt-check: 48e123c2f0e7
