#!/usr/bin/env python3
"""NIPR code-safety guard (DEC-NIPR).

Enforces the 7 non-overridable NIPR invariants across PowerShell, Python,
shell scripts, workflows, and generated paste bundles:
  1. Zero -ExecutionPolicy Bypass / Unrestricted anywhere (defensive clearing
     of inherited PSExecutionPolicyPreference is allowed).
  2. Zero inline C# compilation (Add-Type -MemberDefinition/-TypeDefinition,
     csc.exe, CodeDomProvider).
  3. Zero .ps1 script execution or staging under %TEMP% (GetTempPath / $env:TEMP).
  4. Zero hardcoded tenant/OneDrive paths ('OneDrive - United States Air Force',
     or non-placeholder https://<tenant>.example/sites/<name> in code).
  5. Zero Invoke-Expression (iex, also at the end of a pipeline),
     [ScriptBlock]::Create, $ExecutionContext.InvokeCommand.InvokeScript /
     NewScriptBlock, -EncodedCommand, Kind = 'base64' paste embeds,
     base64-encoded .zip/binary blobs, literal >256-char base64 payloads
     decoded with FromBase64String or embedded as data URIs,
     or TLS downgrade (-bor 3072, Ssl3, Tls, Tls11, or the values 48/192/768).
  6. Mandatory security-reviewer comment block directly above any
     -WindowStyle Hidden or WScript.Shell .lnk creation explaining its benign
     GUI-host purpose: a comment with the marker "SECURITY-REVIEWER:" (or
     "NIPR-6 reviewer:") and a reason after it.
  AMSI (permanent static guard, code NIPR-AMSI): all PowerShell sources and paste bundles (*.ps1, *.psm1, *.psd1, *.txt
     outside tests/) never use hidden child PowerShell (CreateNoWindow, powershell/pwsh -Command,
     -WindowStyle Hidden with -Command or in paste bundles), BindingFlags NonPublic reflection,
     Add-Type -MemberDefinition/-TypeDefinition, DllImport, rogue runspaces (RunspaceFactory/CreateRunspace/
     [powershell]::Create outside the Invoke-AnaxRunspace helper), Assembly::Load, split/concatenated
     base64 in FromBase64String, PowerShell code payloads in here-strings, or literal 'Bypass' token strings.
     Zero inline C# passes anywhere outside tests/.
A PowerShell line that ends with a backtick continues on the next line: the
invariants 2, 3, 5 and 7 read the joined statement. Only files under tests/
may hold negative fixtures (invariants 2 to 7 skip them; invariant 1 does not).
  7. Bounded network timeouts & proxy DefaultNetworkCredentials isolation
     (no unbounded System.Net.WebClient; no UseDefaultCredentials = $true).
  RECON (permanent static guard, code NIPR-RECON, AGENTS.md "No reconnaissance"):
     zero host/port probes (Test-Connection/Test-NetConnection/Test-WSMan), ping
     commands or Win32_PingStatus, DNS/name lookups, network-map tools, raw sockets
     (except localhost Loopback TcpListener), Active Directory/ADSI searches, or
     remote-computer sessions/-ComputerName in PowerShell sources and paste bundles.

Usage:
    python3 scripts/nipr_guard.py [paths...]   # scan repo tracked files or paths
    python3 scripts/nipr_guard.py --test       # run self-test
Prevents: NIPR/MDE cyber compliance violations and insecure script patterns
Network: none.
Writes: none.
Credentials: none.
Standard library only.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

SCAN_SUFFIXES = {".ps1", ".psm1", ".psd1", ".py", ".sh", ".yml", ".yaml", ".txt"}
SKIP_PREFIXES = (
    ".git/",
    "docs/",
    "ref/",
    "node_modules/",
    ".venv/",
)
SELF_REL = "scripts/nipr_guard.py"

# Invariant 1: ExecutionPolicy Bypass / Unrestricted and Unblock-File / Zone.Identifier removal
# PowerShell takes any unique prefix of -ExecutionPolicy (from -ex), the alias -EP, a colon or spaces before the
# value, and a quoted value.
RE_EXEC_BYPASS = re.compile(
    r"(?i)(?:(?<![\w-])-(?:EP|Ex(?:e(?:c(?:u(?:t(?:i(?:o(?:n(?:P(?:o(?:l(?:i(?:cy?)?)?)?)?)?)?)?)?)?)?)?)?)"
    r"(?:\s*:\s*|\s+)['\"]?(?:Bypass|Unrestricted)\b"
    r"|Set-ExecutionPolicy\s+[^\r\n]*\b(?:Bypass|Unrestricted)\b)"
)
RE_UNBLOCK = re.compile(
    r"(?i)(?:\bUnblock-File\b"
    r"|(?:Remove-Item|Clear-Content|del|erase|ri|clc)\b[^\r\n]*Zone\.Identifier\b"
    r"|Zone\.Identifier\b[^\r\n]*(?:Remove-Item|Clear-Content)\b)"
)

# Invariant 2: Inline C# compilation (Add-Type -AssemblyName is allowed; zero inline C# passes outside tests/)
RE_INLINE_CS = re.compile(
    r"(?i)(?:Add-Type\s+[^\r\n]*-(?:MemberDef(?:inition)?|TypeDef(?:inition)?|CodeDomProvider)\b"
    r"|\bcsc\.exe\b)"
)
# Splatting: a hashtable key for Add-Type (@{ TypeDefinition = ... }; Add-Type @p).
RE_INLINE_CS_SPLAT = re.compile(r"(?i)(?:^|[@{;(\s])['\"]?(?:MemberDefinition|TypeDefinition)['\"]?\s*=")

# Invariant 3: %TEMP% .ps1 execution/staging
RE_TEMP_PS1 = re.compile(
    r"(?i)(?:(?:GetTempPath\(\)|\$env:(?:TEMP|TMP)|%TEMP%)[^\r\n]*\.ps1\b"
    r"|\.ps1[^\r\n]*(?:GetTempPath\(\)|\$env:(?:TEMP|TMP)|%TEMP%))"
)

# Invariant 4: Hardcoded OneDrive / tenant paths
RE_HARDCODED_ONEDRIVE = re.compile(r"(?i)OneDrive\s*-\s*United\s+States\s+Air\s+Force")
RE_HARDCODED_SITE = re.compile(r"(?i)https://usaf\.dps\.mil/(?:sites|teams)/([A-Za-z0-9._-]+)")
PLACEHOLDER_SITE_SLUGS = {"example", "sample", "test-site", "your-site", "team-site", "demo"}

# Invariant 5: Dynamic code execution, encoded commands, base64 PS paste embeds & TLS downgrade
# iex as a command: followed by a space, "(", ";", ")", "}", "|" or the line end (so "$c | iex" is caught; "iex/x" in
# prose is not a command).
RE_IEX = re.compile(r"(?i)(?:\bInvoke-Expression\b|(?<![\w$-])iex(?=[\s();|}]|$))")
RE_SB_CREATE = re.compile(
    r"(?i)(?:\[ScriptBlock\]::Create\s*\(|\bInvokeCommand\s*\.\s*(?:InvokeScript|NewScriptBlock)\s*\()"
)
# TLS 1.0 is the enum value Tls (not Tls12/Tls13); the numbers are Ssl3 (48), Tls (192) and Tls11 (768).
RE_TLS_DOWNGRADE = re.compile(
    r"(?i)(?:-bor\s*3072\b|SecurityProtocolType\]\s*::\s*['\"]?(?:Ssl3|Tls|Tls11)\b"
    r"|SecurityProtocol\s*=\s*(?:\[[^\]]*\]\s*)?\(?\s*(?:48|192|768)\b"
    r"|SecurityProtocolType\]\s*\(?\s*(?:48|192|768)\b"
    r"|-bor\s*\(?\s*(?:48|192|768)\b|(?:SecurityProtocol\s*=|SecurityProtocolType\])\s*['\"](?:Ssl3|Tls|Tls11)['\"])"
)
RE_ENCODED_CMD = re.compile(
    r"(?i)(?:(?<![A-Za-z0-9_-])-(?:Encoded(?:Command|Comman|Comma|Comm|Com|Co|C)?|Encode|Encod|Enco|Enc|EC)\b"
    r"|\b(?:powershell|pwsh)(?:\.exe)?\b[^\r\n]*\s-e\s+[A-Za-z0-9+/=]{16,})"
)
BASE64_MAX_LITERAL_LEN = 256
RE_BASE64_KIND = re.compile(r"(?i)\bKind\s*=\s*['\"]base64['\"]")
RE_BASE64_ZIP_BLOB = re.compile(r"(?<![A-Za-z0-9+/])UEsDB[A-Za-z0-9+/]{15,}={0,2}")
RE_BASE64_DATA_URI = re.compile(
    r"(?i)data:[A-Za-z0-9.+/-]+(?:;[^;,'\"\s]+)*;base64,[A-Za-z0-9+/=]{257,}"
)
RE_FROMBASE64_CALL = re.compile(r"(?i)\bFromBase64String\s*\(")
RE_FROMBASE64_LITERAL = re.compile(
    r"(?i)\bFromBase64String\s*\(\s*\(?\s*['\"][A-Za-z0-9+/=\s]{257,}['\"]"
)
RE_BASE64_LONG_LITERAL = re.compile(r"['\"]([A-Za-z0-9+/]{257,}={0,2})['\"]")
RE_BASE64_BLOCK_LINE = re.compile(r"^[A-Za-z0-9+/]{40,}={0,2}$")

# Invariant 6: -WindowStyle Hidden & WScript.Shell .lnk creation
RE_HIDDEN_OR_LNK = re.compile(
    r"(?i)(?:-WindowStyle\s+Hidden\b|WScript\.Shell\b|CreateShortcut\s*\()"
)
# A fixed marker and a reason after it (a common word such as "console" in any comment is not enough).
RE_REVIEWER_COMMENT = re.compile(r"(?i)(?:SECURITY[- ]REVIEWER|NIPR-6\s+reviewer)\s*:\s*\S.{9,}")

# Invariant 7: Unbounded WebClient & DefaultNetworkCredentials leak
RE_WEBCLIENT = re.compile(
    r"(?i)(?:New-Object\s+[^\r\n]*Net\.WebClient\b|\[(?:System\.)?Net\.WebClient\]::new\b)"
)
RE_DEFAULT_CREDS_TRUE = re.compile(r"(?i)UseDefaultCredentials\s*=\s*\$true\b")

# No-reconnaissance guard (AGENTS.md "No reconnaissance"; migrated from anax/scripts/no_recon.py).
RECON_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("host or port test", re.compile(r"(?i)\b(?:Test-Connection|Test-NetConnection|Test-WSMan)\b")),
    ("ping", re.compile(r"(?i)(?:(?<![/\w.-])(?:ping\.exe\b|ping(?=\s+[^=\s]))|\bWin32_PingStatus\b)")),
    ("name lookup", re.compile(
        r"(?i)\b(?:Resolve-DnsName|nslookup|GetHostEntry|GetHostAddresses|GetHostByName)\b|\[(?:System\.)?Net\.Dns\]"
    )),
    ("network map", re.compile(
        r"(?i)\b(?:Get-NetNeighbor|Get-NetRoute|Find-NetRoute|Get-NetTCPConnection"
        r"|tracert|pathping|nbtstat|netstat|arp|nmap|portqry|nltest)\b"
        r"|\bnet(?:\.exe)?\s+view\b|\bqwinsta\b"
    )),
    ("raw socket", re.compile(r"(?i)\bSockets\.(?:TcpClient|UdpClient|TcpListener|Socket)\b")),
    ("directory search", re.compile(
        r"(?i)\bGet-AD(?:User|Computer|Group|Object|Domain|Forest|OrganizationalUnit|DomainController"
        r"|Trust|Site|Subnet|RootDSE|ServiceAccount|Principal|Account|Replication|FineGrained|DefaultDomain)[A-Za-z]*\b"
        r"|\bDirectory(?:Searcher|Entry)\b|\[adsi(?:searcher)?\]"
    )),
    ("other computer", re.compile(r"(?i)\b(?:New-PSSession|Enter-PSSession|New-CimSession)\b|(?<!\w)-ComputerName\b")),
)
# Localhost ephemeral port binding for local HTML WebBridge is not network reconnaissance.
RE_LOOPBACK_LISTENER = re.compile(
    r"(?i)\bSockets\.TcpListener\s*\(\s*"
    r"(?:\[(?:System\.)?Net\.IPAddress\]::Loopback|['\"]127\.0\.0\.1['\"])"
)


# AMSI guard: patterns that Defender/AMSI flags in PowerShell sources and paste bundles.
AMSI_SUFFIXES = {".ps1", ".psm1", ".psd1", ".txt"}
AMSI_EXEMPT_DIRS = {"tests"}
RE_CREATE_NO_WINDOW = re.compile(r"(?i)\bCreateNoWindow\b")
RE_CMD_PARAM = re.compile(r"(?i)(?<![\w-])-(?:Command|Comman|Comma|Comm|Com|Co|C)(?![\w-])")
RE_CHILD_PS = re.compile(r"(?i)\b(?:powershell|pwsh)(?:\.exe)?\b")
RE_HIDDEN_STYLE = re.compile(
    r"(?i)(?:(?<![\w-])-(?:WindowStyle|WindowStyl|WindowSty|WindowSt|WindowS|Window|Windo|Wind|Win|Wi|W)"
    r"\s*[:\s]\s*['\"]?(?:Hidden|1)\b"
    r"|ProcessWindowStyle\]\s*::\s*Hidden\b)"
)
RE_NONPUBLIC = re.compile(r"(?i)\bNonPublic\b")
RE_DLLIMPORT = re.compile(r"(?i)\bDllImport\b")
RE_ROGUE_RUNSPACE = re.compile(
    r"(?i)\bRunspaceFactory\b|\bCreateRunspace(?:Pool)?\b"
    r"|\[(?:(?:System\.)?Management\.Automation\.)?powershell\]\s*::\s*Create\b"
)
RE_ANAX_RUNSPACE_HELPER = re.compile(r"(?i)\bfunction\s+Invoke-AnaxRunspace\b")
RE_ASSEMBLY_LOAD = re.compile(
    r"(?i)(?:\[(?:System\.)?Reflection\.Assembly\]\s*::\s*Load"
    r"|\[(?:System\.)?AppDomain\]\s*::\s*CurrentDomain\s*\.\s*Load\s*\()"
)
RE_SPLIT_BASE64 = re.compile(r"(?i)\bFromBase64String\s*\([^\n]*(?:\+|-join\b)")
RE_SPLIT_BASE64_ML = re.compile(r"(?i)\bFromBase64String\s*\([^)]{0,400}(?:\+|-join\b)", re.S)
RE_BYPASS_LITERAL = re.compile(r"""(?i)['"]\s*Bypass\s*['"]|['"]\s*By\s*['"]\s*\+\s*['"]\s*pass\s*['"]""")
RE_HERESTRING_OPEN_S = re.compile(r"@'$")
RE_HERESTRING_OPEN_D = re.compile(r'@"$')
RE_HERESTRING_CLOSE_S = re.compile(r"^'@")
RE_HERESTRING_CLOSE_D = re.compile(r'^"@')
RE_PS_CODE_PAYLOAD = re.compile(
    r"(?i)(?:\b(?:param\s*\(|function\s+[A-Za-z]|Add-Type\b|Invoke-[A-Za-z]+\b"
    r"|Start-Process\b|Import-Module\b|Connect-PnPOnline\b)"
    r"|\[System(?:\.[A-Za-z0-9_]+)+\]\s*::)"
)


def _amsi_in_scope(rel_path: str) -> bool:
    """Return True if rel_path is a PowerShell source or paste bundle subject to AMSI checks (not top-level tests/)."""
    if pathlib.PurePosixPath(rel_path).suffix.lower() not in AMSI_SUFFIXES:
        return False
    return not _is_test_file(rel_path)


def _scan_helper_braces(
    code: str, start: int, in_helper: bool, pending_open: bool, depth: int
) -> tuple[bool, bool, int, bool]:
    """Advance Invoke-AnaxRunspace brace-depth state across one non-comment code line.

    Args:
        code: non-comment PowerShell code text for the line.
        start: character offset in code where scanning begins.
        in_helper: whether we are currently inside the helper function body.
        pending_open: whether function Invoke-AnaxRunspace was seen and awaits its opening brace.
        depth: current brace nesting depth inside the helper body.

    Returns:
        Tuple of (in_helper, pending_open, depth, line_in_helper).
    """
    line_in = in_helper
    quote, i = "", start
    while i < len(code):
        ch = code[i]
        if quote:
            if quote == '"' and ch == "`" and i + 1 < len(code):
                i += 2
                continue
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == "{":
            if pending_open:
                in_helper, pending_open, depth, line_in = True, False, 1, True
            elif in_helper:
                depth += 1
        elif ch == "}" and in_helper:
            depth -= 1
            if depth == 0:
                in_helper = False
        i += 1
    return in_helper, pending_open, depth, line_in


def _anax_runspace_lines(rel_path: str, lines: list[str], suffix: str) -> set[int]:
    """Return 0-based line indices inside the brace-delimited body of function Invoke-AnaxRunspace.

    Args:
        rel_path: relative path to the file being scanned (only engine/ and .txt may host the helper).
        lines: full list of source lines in the file.
        suffix: lower-case file suffix.

    Returns:
        Set of 0-based line indices inside the Invoke-AnaxRunspace function body.
    """
    norm = rel_path.replace("\\", "/").lower()
    if suffix != ".txt" and not norm.startswith("engine/"):
        return set()
    allowed: set[int] = set()
    in_helper, pending_open, depth = False, False, 0
    for idx, raw in enumerate(lines):
        if is_comment_line(raw, suffix):
            continue
        code = _code_part(raw)
        start = 0
        if not in_helper and not pending_open:
            m = RE_ANAX_RUNSPACE_HELPER.search(code)
            if not m:
                continue
            pending_open, start = True, m.end()
        in_helper, pending_open, depth, line_in = _scan_helper_braces(code, start, in_helper, pending_open, depth)
        if line_in:
            allowed.add(idx)
    return allowed


def _amsi_statement_findings(statement: str, is_anax_helper: bool = False, is_txt: bool = False) -> list[str]:
    """Return the AMSI finding messages for one statement of app-owned code.

    Args:
        statement: one statement (a raw line or a joined backtick-continued statement) without its comment.
        is_anax_helper: True when the statement is inside the Invoke-AnaxRunspace function body.
        is_txt: True when the file is a .txt paste bundle (-WindowStyle Hidden always blocked).

    Returns:
        List of finding messages (empty when the statement is clean).
    """
    msgs: list[str] = []
    if RE_CREATE_NO_WINDOW.search(statement):
        msgs.append("hidden child process (CreateNoWindow) forbidden")
    has_cmd = bool(RE_CMD_PARAM.search(statement))
    if has_cmd and RE_CHILD_PS.search(statement):
        msgs.append("child PowerShell with -Command forbidden")
    elif has_cmd and RE_HIDDEN_STYLE.search(statement):
        msgs.append("-WindowStyle Hidden with -Command forbidden")
    if is_txt and RE_HIDDEN_STYLE.search(statement):
        msgs.append("-WindowStyle Hidden forbidden in shipped paste bundles")
    if RE_NONPUBLIC.search(statement):
        msgs.append("BindingFlags NonPublic reflection forbidden")
    if RE_INLINE_CS.search(statement) or RE_INLINE_CS_SPLAT.search(statement) or RE_DLLIMPORT.search(statement):
        msgs.append("Add-Type -MemberDefinition/-TypeDefinition / DllImport forbidden")
    if RE_ROGUE_RUNSPACE.search(statement) and not is_anax_helper:
        msgs.append("rogue runspace (RunspaceFactory/CreateRunspace/[powershell]::Create) forbidden outside Invoke-AnaxRunspace helper")
    if RE_ASSEMBLY_LOAD.search(statement):
        msgs.append("Assembly::Load forbidden")
    if RE_SPLIT_BASE64.search(statement):
        msgs.append("split/concatenated base64 in FromBase64String forbidden")
    if RE_BYPASS_LITERAL.search(statement):
        msgs.append("literal 'Bypass' token string forbidden")
    return msgs


def _check_amsi(rel_path: str, lines: list[str]) -> list[str]:
    """Check PowerShell source or paste bundle for AMSI trigger patterns.

    Args:
        rel_path: relative path to the file being scanned.
        lines: full list of lines in the file.

    Returns:
        List of NIPR-AMSI finding strings (empty for an exempt path).
    """
    if not _amsi_in_scope(rel_path):
        return []
    findings: list[str] = []
    suffix = pathlib.PurePosixPath(rel_path).suffix.lower()
    is_txt = suffix == ".txt"
    helper_lines = _anax_runspace_lines(rel_path, lines, suffix)
    joined = _joined_lines(lines)
    for idx, line in enumerate(lines):
        if is_comment_line(line, suffix):
            continue
        in_helper = idx in helper_lines
        statement = joined[idx]
        for text in {line, statement} - {None}:
            for msg in _amsi_statement_findings(_code_part(text), in_helper, is_txt):
                finding = f"{rel_path}:{idx + 1}: NIPR-AMSI {msg}"
                if finding not in findings:
                    findings.append(finding)
    code_body = "\n".join("" if is_comment_line(ln, suffix) else _code_part(ln) for ln in lines)
    for m in RE_SPLIT_BASE64_ML.finditer(code_body):
        lineno = code_body[:m.start()].count("\n") + 1
        finding = f"{rel_path}:{lineno}: NIPR-AMSI split/concatenated base64 in FromBase64String forbidden"
        if finding not in findings:
            findings.append(finding)
    findings.extend(_check_amsi_herestrings(rel_path, lines))
    return findings


def _check_amsi_herestrings(rel_path: str, lines: list[str]) -> list[str]:
    """Flag here-strings whose body contains PowerShell code payloads.

    Args:
        rel_path: relative path to the file being scanned.
        lines: full list of lines in the file.

    Returns:
        List of NIPR-AMSI finding strings (empty when no executable here-strings found).
    """
    if not _amsi_in_scope(rel_path):
        return []
    findings: list[str] = []
    in_here = False
    here_start = 0
    close_re: re.Pattern[str] | None = None
    reported = False
    for idx, line in enumerate(lines):
        stripped = line.rstrip()
        if not in_here:
            if RE_HERESTRING_OPEN_S.search(stripped):
                in_here, here_start, close_re, reported = True, idx, RE_HERESTRING_CLOSE_S, False
            elif RE_HERESTRING_OPEN_D.search(stripped):
                in_here, here_start, close_re, reported = True, idx, RE_HERESTRING_CLOSE_D, False
        else:
            if close_re is not None and close_re.match(line):
                in_here = False
                continue
            if not reported and RE_PS_CODE_PAYLOAD.search(line):
                findings.append(
                    f"{rel_path}:{here_start + 1}: NIPR-AMSI PowerShell code payload inside here-string forbidden"
                )
                reported = True
    return findings


def is_comment_line(line: str, suffix: str) -> bool:
    """Return True when a line is purely a comment."""
    stripped = line.lstrip()
    if not stripped:
        return True
    if suffix in {".ps1", ".psm1", ".psd1", ".py", ".sh", ".yml", ".yaml"}:
        return stripped.startswith("#")
    return False


def has_reviewer_comment_above(lines: list[str], idx: int, window: int = 8) -> bool:
    """Return True if a security-reviewer comment block appears within window lines above idx.

    Args:
        lines: list of source lines in the file.
        idx: zero-based line index of the target statement.
        window: maximum number of preceding comment lines to check.

    Returns:
        True if an authorized reviewer comment block was found, False otherwise.
    """
    start = max(0, idx - window)
    comment_lines = []
    for i in range(idx - 1, start - 1, -1):
        stripped = lines[i].lstrip()
        if not stripped:
            continue
        if stripped.startswith("#") or stripped.startswith("<#"):
            comment_lines.append(stripped)
        else:
            break
    if not comment_lines:
        return False
    block = " ".join(comment_lines)
    return bool(RE_REVIEWER_COMMENT.search(block))


def _is_test_file(rel_path: str) -> bool:
    """Return True if rel_path is under the top-level tests/ folder, the only place for negative fixtures.

    A file named like a test (test_*, *_test.py, *.tests.ps1) elsewhere, for example under scripts/gov/, is scanned:
    a name alone must not exempt a file that can reach a gov device.
    """
    return rel_path.replace("\\", "/").startswith("tests/")


def _code_part(line: str) -> str:
    """Return line without a trailing PowerShell '#' comment (a '#' outside quotes at the start of a token).

    Args:
        line: one source line.

    Returns:
        The text before the comment, or the whole line when it has none.
    """
    quote = ""
    for pos, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (pos == 0 or line[pos - 1].isspace() or line[pos - 1] == ";"):
            return line[:pos]
    return line


def _joined_lines(lines: list[str]) -> list[str | None]:
    """Return, for each line, the statement it starts with its backtick-continued lines joined (PowerShell).

    A backtick continues a line only when it ends the code part: a backtick at the end of a comment does not,
    because a PowerShell comment ends at the end of its line.

    Args:
        lines: list of source lines in the file.

    Returns:
        A list as long as lines: item i is line i plus each next line while its code part ends with a backtick;
        None for a line that continues the line above. scan_text scans each raw line as well, so no line is skipped.
    """
    out: list[str | None] = []
    i = 0
    while i < len(lines):
        text, j = lines[i], i
        while j + 1 < len(lines):
            code = _code_part(text).rstrip()
            if not code.endswith("`") or not code.strip():
                break
            j += 1
            text = code[:-1] + " " + lines[j].strip()
        out.append(text)
        out.extend([None] * (j - i))
        i = j + 1
    return out


def _check_ps_invariants(
    rel_path: str, suffix: str, idx: int, line: str, lines: list[str]
) -> list[str]:
    """Check PowerShell-specific NIPR invariants (2, 3, 5, 6, 7) on one line.

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case extension of the file.
        idx: zero-based line index.
        line: text of the line.
        lines: full list of lines in the file.

    Returns:
        List of violation finding strings.
    """
    findings: list[str] = []
    lineno = idx + 1
    if suffix in {".ps1", ".psm1"} and RE_INLINE_CS_SPLAT.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-2 inline C# compilation (Add-Type splatted TypeDefinition/MemberDefinition) forbidden")
    if RE_INLINE_CS.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-2 inline C# compilation (Add-Type/csc.exe) forbidden")
    if RE_TEMP_PS1.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-3 .ps1 execution/staging in %TEMP% forbidden")
    if RE_IEX.search(line) or RE_SB_CREATE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-5 Invoke-Expression / [ScriptBlock]::Create / InvokeScript forbidden")
    if RE_TLS_DOWNGRADE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-5 TLS 1.0/1.1 downgrade (-bor 3072 / Ssl3 / Tls / Tls11 / 48 / 192 / 768) forbidden")
    if RE_BASE64_KIND.search(line):
        findings.append(
            f"{rel_path}:{lineno}: NIPR-5 Kind = 'base64' paste embed forbidden (use Kind = 'text' and plain-text files)"
        )
    if RE_BASE64_ZIP_BLOB.search(line):
        findings.append(
            f"{rel_path}:{lineno}: NIPR-5 base64-encoded ZIP/binary blob (UEsDB...) forbidden"
        )
    if RE_BASE64_DATA_URI.search(line):
        findings.append(
            f"{rel_path}:{lineno}: NIPR-5 embedded literal base64 data URI (>{BASE64_MAX_LITERAL_LEN} chars) forbidden"
        )
    if RE_FROMBASE64_LITERAL.search(line):
        findings.append(
            f"{rel_path}:{lineno}: NIPR-5 literal base64 payload (>{BASE64_MAX_LITERAL_LEN} chars) in FromBase64String forbidden"
        )
    if suffix in {".ps1", ".psm1"} and RE_HIDDEN_OR_LNK.search(line):
        if not has_reviewer_comment_above(lines, idx):
            findings.append(
                f"{rel_path}:{lineno}: NIPR-6 -WindowStyle Hidden or WScript.Shell .lnk "
                "requires a security-reviewer comment block directly above ('# SECURITY-REVIEWER: <reason>')"
            )
    if RE_WEBCLIENT.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-7 unbounded WebClient forbidden (use bounded HttpWebRequest/TimeoutSec)")
    if RE_DEFAULT_CREDS_TRUE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-7 UseDefaultCredentials = $true forbidden on external targets")
    findings.extend(_check_recon(rel_path, lineno, line))
    return findings


def _check_recon(rel_path: str, lineno: int, line: str) -> list[str]:
    """Check one PowerShell or paste statement for network-reconnaissance patterns (NIPR-RECON).

    Args:
        rel_path: relative path to the file being scanned.
        lineno: 1-based line number of the statement.
        line: raw or backtick-joined statement text.

    Returns:
        List of NIPR-RECON finding strings (empty when clean).
    """
    code = _code_part(line)
    hits: list[str] = []
    for kind, pattern in RECON_RULES:
        for match in pattern.finditer(code):
            if kind == "raw socket" and RE_LOOPBACK_LISTENER.search(code):
                continue
            hits.append(f"{rel_path}:{lineno}: NIPR-RECON {kind} forbidden ({match.group(0)})")
    return hits


def _check_base64_blocks(rel_path: str, suffix: str, lines: list[str]) -> list[str]:
    """Check for multi-line base64 binary blocks and >256-char literals decoded via FromBase64String.

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case extension of the file.
        lines: full list of lines in the file.

    Returns:
        List of NIPR-5 violation finding strings.
    """
    findings: list[str] = []
    run_start: int | None = None
    run_lines = 0
    run_chars = 0
    has_from_b64 = False

    def _flush_run() -> None:
        """Record a NIPR-5 finding when the active multi-line base64 run exceeds the limit."""
        if run_start is not None and run_lines >= 2 and run_chars > BASE64_MAX_LITERAL_LEN:
            findings.append(
                f"{rel_path}:{run_start + 1}: NIPR-5 multi-line base64 binary data block "
                f"({run_chars} chars > {BASE64_MAX_LITERAL_LEN}) forbidden"
            )

    for idx, line in enumerate(lines):
        if is_comment_line(line, suffix):
            _flush_run()
            run_start, run_lines, run_chars = None, 0, 0
            continue
        if RE_FROMBASE64_CALL.search(line):
            has_from_b64 = True
        stripped = line.strip()
        if RE_BASE64_BLOCK_LINE.match(stripped):
            if run_start is None:
                run_start = idx
            run_lines += 1
            run_chars += len(stripped)
        else:
            _flush_run()
            run_start, run_lines, run_chars = None, 0, 0
    _flush_run()

    if has_from_b64:
        for idx, line in enumerate(lines):
            if is_comment_line(line, suffix):
                continue
            if RE_BASE64_DATA_URI.search(line) or RE_FROMBASE64_LITERAL.search(line):
                continue
            if RE_BASE64_LONG_LITERAL.search(line):
                findings.append(
                    f"{rel_path}:{idx + 1}: NIPR-5 literal base64 payload "
                    f"(>{BASE64_MAX_LITERAL_LEN} chars) in file using FromBase64String forbidden"
                )
    return findings


def scan_text(rel_path: str, text: str) -> list[str]:
    """Scan a file's text against all 7 DEC-NIPR invariants and return findings.

    Args:
        rel_path: relative path to the file being scanned.
        text: contents of the file as string.

    Returns:
        List of violation finding strings.
    """
    findings: list[str] = []
    suffix = pathlib.PurePosixPath(rel_path).suffix.lower()
    lines = text.splitlines()
    is_test = _is_test_file(rel_path)
    joined: list[str | None] = _joined_lines(lines) if suffix in {".ps1", ".psm1", ".psd1", ".txt"} else list(lines)

    for idx, line in enumerate(lines):
        # Scan the raw line and, when it starts a backtick-continued statement, the joined statement too:
        # a line is never skipped because of the line above it.
        texts = [] if is_comment_line(line, suffix) else [line]
        statement = joined[idx]
        if statement is not None and statement != line and not is_comment_line(statement, suffix):
            texts.append(statement)
        for text in texts:
            for finding in _scan_statement(rel_path, suffix, idx, text, lines, is_test):
                if finding not in findings:
                    findings.append(finding)
    for finding in _check_amsi(rel_path, lines):
        if finding not in findings:
            findings.append(finding)
    if not is_test and suffix in {".ps1", ".psm1", ".psd1", ".txt"}:
        for finding in _check_base64_blocks(rel_path, suffix, lines):
            if finding not in findings:
                findings.append(finding)
    return findings


def _scan_statement(
    rel_path: str, suffix: str, idx: int, statement: str, lines: list[str], is_test: bool
) -> list[str]:
    """Check one statement (a raw line or a joined backtick-continued statement) against the invariants.

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case extension of the file.
        idx: zero-based index of the line the statement starts on.
        statement: text to check.
        lines: full list of lines in the file.
        is_test: True for a fixture under tests/ (only invariant 1 applies).

    Returns:
        List of violation finding strings.
    """
    findings: list[str] = []
    lineno = idx + 1
    # Invariant 1 applies everywhere (including tests & CI workflows)
    if RE_EXEC_BYPASS.search(statement):
        findings.append(f"{rel_path}:{lineno}: NIPR-1 -ExecutionPolicy Bypass/Unrestricted forbidden")
    if is_test:
        return findings
    if RE_ENCODED_CMD.search(statement):
        findings.append(f"{rel_path}:{lineno}: NIPR-5 -EncodedCommand forbidden")
    if suffix in {".ps1", ".psm1", ".txt"} and RE_UNBLOCK.search(statement):
        findings.append(f"{rel_path}:{lineno}: NIPR-1 Unblock-File / Zone.Identifier removal forbidden")
    # Invariant 4: hardcoded OneDrive / tenant paths
    if RE_HARDCODED_ONEDRIVE.search(statement):
        findings.append(f"{rel_path}:{lineno}: NIPR-4 hardcoded 'OneDrive - United States Air Force' path forbidden")
    for match in RE_HARDCODED_SITE.finditer(statement):
        slug = match.group(1).lower()
        if slug not in PLACEHOLDER_SITE_SLUGS:
            findings.append(f"{rel_path}:{lineno}: NIPR-4 hardcoded tenant site URL forbidden ({match.group(0)})")
    if suffix in {".ps1", ".psm1", ".psd1", ".txt"}:
        findings.extend(_check_ps_invariants(rel_path, suffix, idx, statement, lines))
    return findings


def tracked_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Return git-tracked files under root, falling back to rglob when not a git repo.

    Args:
        root: repository root Path.

    Returns:
        List of Path objects for tracked files.
    """
    res = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0 and res.stdout:
        paths = []
        for entry in res.stdout.split("\0"):
            if entry:
                p = root / entry
                if p.is_file():
                    paths.append(p)
        return paths
    return [p for p in root.rglob("*") if p.is_file()]


def should_scan(rel_path: str) -> bool:
    """Return True if rel_path should be scanned by nipr_guard."""
    norm = rel_path.replace("\\", "/")
    if norm == SELF_REL:
        return False
    if any(norm.startswith(prefix) for prefix in SKIP_PREFIXES):
        return False
    return pathlib.PurePosixPath(norm).suffix.lower() in SCAN_SUFFIXES


def scan_repo(root: pathlib.Path, paths: list[str] | None = None) -> list[str]:
    """Scan all eligible files under root (or explicit paths) and return findings.

    Args:
        root: repository root directory Path.
        paths: optional list of string file paths to scan explicitly.

    Returns:
        List of violation finding strings across all scanned targets.
    """
    findings: list[str] = []
    if paths:
        targets = [pathlib.Path(p).resolve() for p in paths]
    else:
        targets = tracked_files(root)
    for path in targets:
        if not path.is_file():
            continue
        try:
            rel = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            rel = path.name
        if not paths and not should_scan(rel):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        findings.extend(scan_text(rel, text))
    return findings


def _pinvoke_test_cases() -> list[tuple[str, str, str, str]]:
    """Build NIPR-2 P/Invoke unit test cases (all inline C# now forbidden outside tests/).

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    dpi_bad = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();'"
    )
    aumid_bad = (
        "Add-Type -Namespace Anax -Name Aumid -MemberDefinition "
        "'[DllImport(\"shell32.dll\")] public static extern int "
        "SetCurrentProcessExplicitAppUserModelID(string id);'"
    )
    sneaky = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"kernel32.dll\")] public static extern IntPtr GetCurrentProcess();'"
    )
    return [
        ("NIPR-2 catches DPI P/Invoke (no longer allowed)", "engine/ui.ps1", dpi_bad, "NIPR-2"),
        ("NIPR-2 catches DPI P/Invoke in the Anax namespace", "engine/ui.ps1", dpi_bad, "NIPR-2"),
        ("NIPR-2 catches AUMID P/Invoke (no longer allowed)", "engine/ui.ps1", aumid_bad, "NIPR-2"),
        ("NIPR-2 catches non-DPI DllImport in Anax.Dpi", "engine/ui.ps1", sneaky, "NIPR-2"),
    ]


def _encoded_code_test_cases() -> list[tuple[str, str, str, str]]:
    """Build NIPR-5 encoded-command and base64 PowerShell paste-embed test cases.

    Args:
        None.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    enc_full = "powershell.exe -Encoded" + "Command JABhAD0AMQA="
    enc_encod = "powershell.exe -Enc" + "od JABhAD0AMQA="
    enc_enco = "pwsh -En" + "co JABhAD0AMQA="
    enc_short = "powershell.exe -E" + "nc JABhAD0AMQA="
    enc_ec = "pwsh -E" + "C JABhAD0AMQA="
    enc_e = "powershell.exe -NoProfile -" + "e JABhAD0AMQAwADAAMAAwAA=="
    b64_kind = "Kind = 'ba" + "se64'"
    psm1_b64 = "$files += @{ Dir = 'src'; Name = 'Foo.psm1'; " + b64_kind + "; Sha = '0123456789ab' }"
    ps1_b64 = "$files += @{ " + b64_kind + "; Dir = 'src'; Name = 'Run.ps1'; Sha = '0123456789ab' }"
    zip_b64 = "$files += @{ Dir = 'flow'; Name = '90161Z-T24-full-flows-r6.zip'; " + b64_kind + " }"
    psm1_txt = "$files += @{ Dir = 'src'; Name = 'Foo.psm1'; Kind = 'text'; Sha = '0123456789ab' }"
    area52_ok = "$url = 'https://org.area52.example/sites/example'"   # invented host (AGENTS.md "Data boundary": example in code)
    return [
        ("NIPR-5 catches -EncodedCommand in ps1", "engine/run.ps1", enc_full, "NIPR-5"),
        ("NIPR-5 catches -Encod prefix in ps1", "engine/run.ps1", enc_encod, "NIPR-5"),
        ("NIPR-5 catches -Enco prefix in ps1", "engine/run.ps1", enc_enco, "NIPR-5"),
        ("NIPR-5 catches -Enc alias in txt paste", "dist/paste.txt", enc_short, "NIPR-5"),
        ("NIPR-5 catches -EC alias in workflow", ".github/workflows/ci.yml", enc_ec, "NIPR-5"),
        ("NIPR-5 catches powershell -e <base64>", "engine/run.ps1", enc_e, "NIPR-5"),
        ("NIPR-5 allows -Encoding UTF8", "engine/run.ps1", "Get-Content $p -Encoding UTF8", ""),
        ("NIPR-5 allows grep -e in shell", "scripts/check.sh", "grep -e foo -e bar file.txt", ""),
        ("NIPR-5 catches Kind='base64' on .psm1 in txt paste", "dist/paste.txt", psm1_b64, "NIPR-5"),
        ("NIPR-5 catches Kind='base64' on .ps1 in txt paste", "dist/paste.txt", ps1_b64, "NIPR-5"),
        ("NIPR-5 catches Kind='base64' on .zip flow embed in txt paste", "dist/paste.txt", zip_b64, "NIPR-5"),
        ("NIPR-5 allows Kind='text' on .psm1 in txt paste", "dist/paste.txt", psm1_txt, ""),
        ("NIPR-5 allows .area52. untouched", "engine/net.ps1", area52_ok, ""),
    ] + _base64_hard_guard_test_cases()


def _base64_hard_guard_test_cases() -> list[tuple[str, str, str, str]]:
    """Build positive and negative NIPR-5 base64 blob and payload test cases.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    b64_kind = "Kind = 'ba" + "se64'"
    png_b64 = "$files += @{ Dir = 'img'; Name = 'logo.png'; " + b64_kind + " }"
    zip_magic = "UEs" + "DBBQAAAAIA" + ("A" * 24)
    long_b64 = "A" * 280
    short_b64 = "SGVsbG8="
    from_b64 = "[System.Convert]::FromBase64" + "String"
    multiline_block = "\n".join([
        "$blob = @'",
        "A" * 76,
        "B" * 76,
        "C" * 76,
        "D" * 76,
        "'@",
    ])
    var_literal_decode = f"$logo = '{long_b64}'\n$bytes = {from_b64}($logo)"
    data_uri_long = f"$img = 'data:image/svg+xml;ba' + 'se64,' # ok\n$src = 'data:image/svg+xml;base64,{long_b64}'"
    data_uri_short = f"$src = 'data:image/svg+xml;base64,{short_b64}'"
    anax_extract = f"[System.IO.File]::WriteAllBytes($path, {from_b64}(($f.Data -replace '\\s', '')))"
    ion_mime = f"$bytes = {from_b64}($clean)"
    anax_kind_eq = "if ($f.Kind -eq 'base64') { $n++ }"
    return [
        ("NIPR-5 catches Kind='base64' on .png in txt paste", "dist/paste.txt", png_b64, "NIPR-5"),
        ("NIPR-5 catches UEsDB zip magic blob in txt paste", "dist/paste.txt", zip_magic, "NIPR-5"),
        ("NIPR-5 catches UEsDB zip magic blob in ps1", "engine/flow.ps1", f"$z = '{zip_magic}'", "NIPR-5"),
        ("NIPR-5 catches multi-line base64 block in txt paste", "dist/paste.txt", multiline_block, "NIPR-5"),
        ("NIPR-5 catches multi-line base64 block in ps1", "engine/logo.ps1", multiline_block, "NIPR-5"),
        ("NIPR-5 catches >256-char literal in FromBase64String", "engine/run.ps1", f"$b = {from_b64}('{long_b64}')", "NIPR-5"),
        ("NIPR-5 catches >256-char variable literal with FromBase64String", "engine/logo.ps1", var_literal_decode, "NIPR-5"),
        ("NIPR-5 catches >256-char base64 data URI in txt paste", "dist/paste.txt", data_uri_long, "NIPR-5"),
        ("NIPR-5 allows variable-arg FromBase64String($clean) in psm1", "src/ContainerText.psm1", ion_mime, ""),
        ("NIPR-5 allows Anax extractor FromBase64String($f.Data) in ps1", "engine/ps/03-files.ps1", anax_extract, ""),
        ("NIPR-5 allows runtime Kind -eq 'base64' check in ps1", "engine/ps/03-files.ps1", anax_kind_eq, ""),
        ("NIPR-5 allows short <=256-char FromBase64String literal", "engine/run.ps1", f"$b = {from_b64}('{short_b64}')", ""),
        ("NIPR-5 allows short <=256-char base64 data URI", "dist/paste.txt", data_uri_short, ""),
    ]


def _sweep_test_cases() -> list[tuple[str, str, str, str]]:
    """Build the test cases of the forms added in the 2026-12-03 sweep (invariants 1, 2, 5, 6 and the test-file scope).

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    iex = "i" + "ex"
    ep = "-Execution" + "Policy"
    bp = "By" + "pass"
    hidden = "Start-Process powershell.exe -ArgumentList '-WindowStyle " + "Hidden -File app.ps1'"
    spt = "[Net.SecurityProtocol" + "Type]"
    sp = "[Net.ServicePointManager]::SecurityProtocol = "
    at = "Add-" + "Type"
    return [
        ("NIPR-5 catches iex at a pipeline end", "engine/run.ps1", "$c | " + iex, "NIPR-5"),
        ("NIPR-5 catches iex at a pipeline end, no spaces", "engine/run.ps1", "$c|" + iex, "NIPR-5"),
        ("NIPR-5 catches iex before a semicolon", "engine/run.ps1", "$c | " + iex + ";", "NIPR-5"),
        ("NIPR-5 allows a variable named like iex", "engine/run.ps1", "$" + iex + "Path = 'a'", ""),
        ("NIPR-5 catches iex closing a subexpression", "engine/run.ps1", "$(Get-Content a | " + iex + ")", "NIPR-5"),
        ("NIPR-5 allows iex/x in a paste note", "dist/paste.txt", "# zero " + iex + "/ScriptBlock calls", ""),
        ("NIPR-5 catches InvokeCommand.InvokeScript", "engine/run.ps1",
         "$ExecutionContext.InvokeCommand.Invoke" + "Script($s)", "NIPR-5"),
        ("NIPR-5 catches InvokeCommand.NewScriptBlock", "engine/run.ps1",
         "& ($ExecutionContext.InvokeCommand.NewScript" + "Block($s))", "NIPR-5"),
        ("NIPR-5 catches TLS 1.0 enum value Tls", "engine/net.ps1", sp + spt + "::Tls", "NIPR-5"),
        ("NIPR-5 catches TLS 1.0 as 192", "engine/net.ps1", sp + "19" + "2", "NIPR-5"),
        ("NIPR-5 catches TLS 1.1 as 768", "engine/net.ps1", sp + "76" + "8", "NIPR-5"),
        ("NIPR-5 catches Ssl3 as a cast of 48", "engine/net.ps1", sp + spt + "4" + "8", "NIPR-5"),
        ("NIPR-5 allows Tls12", "engine/net.ps1", sp + spt + "::Tls12", ""),
        ("NIPR-1 catches the colon form", "engine/run.ps1", "powershell.exe " + ep + ":" + bp + " -File a.ps1", "NIPR-1"),
        ("NIPR-1 catches a quoted value", "engine/run.ps1", "powershell.exe " + ep + ' "' + bp + '" -File a.ps1', "NIPR-1"),
        ("NIPR-1 catches the -ex prefix", ".github/workflows/ci.yml", "powershell -ex " + bp.lower() + " -File a.ps1", "NIPR-1"),
        ("NIPR-1 catches the -exe prefix with Unrestricted", "engine/run.ps1",
         "pwsh -exe Unre" + "stricted -File a.ps1", "NIPR-1"),
        ("NIPR-1 catches Set-ExecutionPolicy with a quoted value", "engine/run.ps1",
         "Set-" + ep[1:] + " " + ep + " '" + bp + "' -Scope Process", "NIPR-1"),
        ("NIPR-1 allows RemoteSigned", "engine/run.ps1", "powershell.exe " + ep + " RemoteSigned -File a.ps1", ""),
        ("NIPR-2 catches Add-Type continued by a backtick", "engine/ui.ps1",
         at + " `\n    -Type" + "Definition $src", "NIPR-2"),
        ("NIPR-2 catches splatted TypeDefinition", "engine/ui.ps1",
         "$p = @{ Type" + "Definition = $src }\n" + at + " @p", "NIPR-2"),
        ("NIPR-2 allows Add-Type -AssemblyName continued by a backtick", "engine/ui.ps1",
         at + " `\n    -AssemblyName System.Drawing", ""),
        ("NIPR-5 catches iex on a continued line", "engine/run.ps1", "Write-Output `\n    ($c | " + iex + ")", "NIPR-5"),
        ("test scope: test_*.ps1 outside tests/ is scanned", "scripts/gov/test_x.ps1", iex + " $a", "NIPR-5"),
        ("test scope: *.tests.ps1 outside tests/ is scanned", "scripts/gov/Run.tests.ps1", iex + " $a", "NIPR-5"),
        ("test scope: a fixture under tests/ is skipped", "tests/Run-Tests.ps1", iex + " $a", ""),
        ("NIPR-6 catches a comment that only names a common word", "engine/run.ps1",
         "# show console text\n" + hidden, "NIPR-6"),
        ("NIPR-6 catches a marker with no reason", "engine/run.ps1", "# SECURITY-" + "REVIEWER:\n" + hidden, "NIPR-6"),
        ("NIPR-6 allows the NIPR-6 reviewer marker with a reason", "engine/run.ps1",
         "# NIPR-6 " + "reviewer: hides only the console behind the visible GUI\n" + hidden, ""),
    ]


def _review_test_cases() -> list[tuple[str, str, str, str]]:
    """Build the test cases from the review of the 2026-12-03 sweep (a comment ending in a backtick, TLS forms).

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    iex = "i" + "ex"
    spt = "[Net.SecurityProtocol" + "Type]"
    sp = "[Net.ServicePointManager]::SecurityProtocol = "
    return [
        ("NIPR-5 catches iex after a comment ending in a backtick", "engine/run.ps1", "# x `\n" + iex + " $a", "NIPR-5"),
        ("NIPR-5 catches iex after a code line whose comment ends in a backtick", "engine/run.ps1",
         "$b = 1 # c `\n" + iex + " $a", "NIPR-5"),
        ("NIPR-5 catches iex after a comment ending in a backtick in a paste", "dist/paste.txt",
         "# x `\n" + iex + " $a", "NIPR-5"),
        ("NIPR-5 catches TLS 1.0 added with -bor 192", "engine/net.ps1",
         sp + "[Net.ServicePointManager]::SecurityProtocol -bor " + "19" + "2", "NIPR-5"),
        ("NIPR-5 catches TLS 1.0 as a quoted string", "engine/net.ps1", sp + "'T" + "ls'", "NIPR-5"),
        ("NIPR-5 catches TLS 1.1 as a quoted cast", "engine/net.ps1", sp + spt + "'Tls" + "11'", "NIPR-5"),
        ("NIPR-5 allows a quoted Tls12", "engine/net.ps1", sp + "'Tls12'", ""),
    ]


def _amsi_zero_exempt_cases() -> list[tuple[str, str, str, str]]:
    """Build zero-exemption NIPR-AMSI test cases (runspaces, here-strings, split-base64, Assembly::Load, Bypass, pastes).

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    app = "src/app/WebBridge.ps1"
    rogue1 = "RunspaceFactory]::CreateRunspace()"
    rogue2 = "$ps = [powershell]::Create()"
    anax_helper = (
        "function Invoke-AnaxRunspace {\n"
        "    $ps = [powershell]::Create()\n"
        "    $rs = [System.Management.Automation.Runspaces.RunspaceFactory]::CreateRunspace()\n"
        "}"
    )
    here_code = "@'\nparam($a, $b)\nfunction Do-Thing { }\n'@"
    here_prose = "@'\nThis is plain prose text.\nNo PowerShell here.\n'@"
    split_b64 = "[Convert]::FromBase64" + "String('ABC' + 'DEF==')"
    split_b64_join = "[Convert]::FromBase64" + "String(($a, $b) -join '')"
    normal_b64 = "[Convert]::FromBase64" + "String($encoded)"
    asm_load = "[System.Reflection.Assembly]::Load($bytes)"
    asm_load2 = "[Reflection.Assembly]::LoadFrom('x.dll')"
    bypass_lit = "$policy = 'By" + "pass'"
    bypass_split = "$ep = 'By" + "' + 'pass'"
    hidden_txt_line = "Start-Process powershell -WindowStyle " + "Hidden -File x.ps1"
    return [
        ("AMSI catches RunspaceFactory in app source", app, rogue1, "NIPR-AMSI"),
        ("AMSI catches [powershell]::Create in app source", app, rogue2, "NIPR-AMSI"),
        ("AMSI catches RunspaceFactory in engine/ (no longer exempt)", "engine/run.ps1", rogue1, "NIPR-AMSI"),
        ("AMSI allows runspace in Invoke-AnaxRunspace helper file", "engine/ps/runspace.ps1", anax_helper, ""),
        ("AMSI catches PowerShell code in here-string", app, here_code, "NIPR-AMSI"),
        ("AMSI allows prose here-string", app, here_prose, ""),
        ("AMSI catches concatenated base64 in FromBase64String", app, split_b64, "NIPR-AMSI"),
        ("AMSI catches -join base64 in FromBase64String", app, split_b64_join, "NIPR-AMSI"),
        ("AMSI allows variable-arg FromBase64String", app, normal_b64, ""),
        ("AMSI catches Assembly::Load in app source", app, asm_load, "NIPR-AMSI"),
        ("AMSI catches Assembly::LoadFrom in engine/", "engine/run.ps1", asm_load2, "NIPR-AMSI"),
        ("AMSI catches literal 'Bypass' string", app, bypass_lit, "NIPR-AMSI"),
        ("AMSI catches split 'By'+'pass' string", app, bypass_split, "NIPR-AMSI"),
        ("AMSI catches -WindowStyle Hidden in txt paste", "paste/bundle.txt", hidden_txt_line, "NIPR-AMSI"),
        ("AMSI catches -WindowStyle Hidden in txt even with reviewer comment",
         "paste/bundle.txt", "# SECURITY-REVIEWER: hides the console\n" + hidden_txt_line, "NIPR-AMSI"),
    ] + _amsi_hardening_cases()


def _amsi_hardening_cases() -> list[tuple[str, str, str, str]]:
    """Build regression test cases for scoped Invoke-AnaxRunspace, expanded runspace/AMSI regexes, and nested tests/.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    app = "src/app/WebBridge.ps1"
    paste_with_rogue = (
        "function Invoke-AnaxRunspace {\n"
        "    $ps = [powershell]::Create()\n"
        "}\n"
        "function Start-RogueWorker {\n"
        "    $ps = [powershell]::Create()\n"
        "}\n"
    )
    comment_spoof = "# function Invoke-AnaxRunspace\n$ps = [powershell]::Create()\n"
    app_spoof = "function Invoke-AnaxRunspace {\n    $ps = [powershell]::Create()\n}\n"
    fq_ps = "$ps = [System.Management.Automation.PowerShell]::Create()"
    ma_ps = "$ps = [Management.Automation.PowerShell]::Create()"
    sp_ps = "$ps = [powershell] :: Create()"
    pool = "$pool = $rf::CreateRunspacePool(1, 5)"
    here_io = "@'\n[System.IO.File]::WriteAllText('a.ps1', 'bad')\n'@"
    td_abbr = "Add-" + "Type -Type" + "Def $src"
    md_abbr = "Add-" + "Type -Member" + "Def $src"
    ws_num = "Start-Process powershell -WindowStyle " + "1 -File x.ps1"
    ws_enum = "$psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::" + "Hidden"
    asm_sp = "[System.Reflection.Assembly] :: Load($bytes)"
    ml_b64 = "[Convert]::FromBase64" + "String(\n  'SGVs' + 'bG8='\n)"
    return [
        ("AMSI catches rogue runspace after Invoke-AnaxRunspace in paste bundle", "paste/ion.txt", paste_with_rogue, "NIPR-AMSI"),
        ("AMSI catches comment-spoofed Invoke-AnaxRunspace", app, comment_spoof, "NIPR-AMSI"),
        ("AMSI catches Invoke-AnaxRunspace defined outside engine/", app, app_spoof, "NIPR-AMSI"),
        ("AMSI catches [System.Management.Automation.PowerShell]::Create", app, fq_ps, "NIPR-AMSI"),
        ("AMSI catches [Management.Automation.PowerShell]::Create", app, ma_ps, "NIPR-AMSI"),
        ("AMSI catches spaced [powershell] :: Create", app, sp_ps, "NIPR-AMSI"),
        ("AMSI catches CreateRunspacePool", app, pool, "NIPR-AMSI"),
        ("AMSI catches nested src/tests/ file (not exempt)", "src/tests/evil.ps1", "$psi.Create" + "NoWindow = $true", "NIPR-AMSI"),
        ("AMSI catches nested paste/tests/ file (not exempt)", "paste/tests/app.txt", ws_num, "NIPR-AMSI"),
        ("AMSI catches multi-segment [System.IO.File]:: in here-string", app, here_io, "NIPR-AMSI"),
        ("AMSI catches Add-Type -TypeDef abbreviation", "engine/ui.ps1", td_abbr, "NIPR-2"),
        ("AMSI catches Add-Type -MemberDef abbreviation", "engine/ui.ps1", md_abbr, "NIPR-2"),
        ("AMSI catches -WindowStyle 1 in paste bundle", "paste/app.txt", ws_num, "NIPR-AMSI"),
        ("AMSI catches ProcessWindowStyle::Hidden in paste bundle", "paste/app.txt", ws_enum, "NIPR-AMSI"),
        ("AMSI catches spaced Assembly :: Load", app, asm_sp, "NIPR-AMSI"),
        ("AMSI catches multiline split base64 in FromBase64String", app, ml_b64, "NIPR-AMSI"),
    ]


def _amsi_test_cases() -> list[tuple[str, str, str, str]]:
    """Build the NIPR-AMSI test cases covering all scanned sources (engine/, paste/, app/, and tests/ exempt).

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    cnw, cmd, hidden = "Create" + "NoWindow", "-Com" + "mand", "-WindowStyle " + "Hidden"
    np_flag = "[Reflection.BindingFlags]'Non" + "Public,Instance'"
    at, md, td = "Add-" + "Type", "-Member" + "Definition", "-Type" + "Definition"
    dll = "[Dll" + "Import(\"user32.dll\")]"
    b64 = "[System.Convert]::FromBase64" + "String($s)"
    dpi = (f"{at} -Namespace Anax -Name Dpi {md} "
           "'[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();'")
    other = f"{at} -Namespace Foo -Name Bar {md} '{dll} public static extern int F();'"
    block = "# >>> anax-ui\n{}\n# <<< anax-ui"
    app, gov = "src/app/WebBridge.ps1", "scripts/gov/App.ps1"
    return [
        ("AMSI catches CreateNoWindow in app source", app, f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches CreateNoWindow in gov script", gov, f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches powershell.exe -Command", app, f"Start-Process powershell.exe {cmd} 'Get-Date'", "NIPR-AMSI"),
        ("AMSI catches pwsh -Command", gov, f"& pwsh -NoProfile {cmd} {{ 1 }}", "NIPR-AMSI"),
        ("AMSI catches pwsh -c alias", gov, "pwsh -c 'Get-Date'", "NIPR-AMSI"),
        ("AMSI catches Hidden paired with -Command", app, f"$a = '{hidden} {cmd} x'", "NIPR-AMSI"),
        ("AMSI catches -w Hidden paired with -Command", app, f"$a = '-w Hidden {cmd} x'", "NIPR-AMSI"),
        ("AMSI catches -win Hidden paired with -c", gov, "$a = '-win Hidden -c x'", "NIPR-AMSI"),
        ("AMSI catches Hidden and -Command on a backtick-continued line", gov, f"$a = '{hidden}' `\n    '{cmd} x'", "NIPR-AMSI"),
        ("AMSI allows Hidden without -Command in app ps1", app,
         "# SECURITY-REVIEWER: hides the console behind the visible GUI host.\n"
         f"Start-Process powershell.exe -ArgumentList '{hidden} -File a.ps1'", ""),
        ("AMSI catches BindingFlags NonPublic", app, f"$f = $t.GetField('x', {np_flag})", "NIPR-AMSI"),
        ("AMSI catches NonPublic enum member", gov, "[Reflection.BindingFlags]::Non" + "Public", "NIPR-AMSI"),
        ("AMSI catches Add-Type MemberDefinition", app, f"{at} {md} '{dll} public static extern int F();'", "NIPR-AMSI"),
        ("AMSI catches Add-Type TypeDefinition", gov, f"{at} {td} $src", "NIPR-AMSI"),
        ("AMSI catches Anax.Dpi outside engine/", app, dpi, "NIPR-AMSI"),
        ("AMSI catches Ion.Dpi outside engine/", "src/Ion.psm1", dpi.replace("Anax", "Ion"), "NIPR-AMSI"),
        ("AMSI catches other MemberDefinition outside engine/", gov, other, "NIPR-AMSI"),
        ("AMSI catches a bare DllImport", gov, dll, "NIPR-AMSI"),
        ("AMSI allows variable-arg FromBase64String in .psm1", "src/ContainerText.psm1", f"$b = {b64}", ""),
        ("AMSI catches CreateNoWindow in .psm1", "src/Util.psm1", f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches CreateNoWindow in .psd1", "src/Util.psd1", f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI skips a comment line", app, f"# {cnw} and {np_flag}", ""),
        ("AMSI skips a trailing comment", app, f"$a = 1 # {cnw}", ""),
        ("AMSI catches CreateNoWindow in engine/ (no longer exempt)", "engine/ps/03-files.ps1", f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches CreateNoWindow in nested engine/ (no longer exempt)", "src/engine/run.ps1", f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches Anax.Dpi in engine/ (no longer exempt)", "engine/ui.ps1", dpi, "NIPR-2"),
        ("AMSI catches CreateNoWindow in paste/ (no longer exempt)", "paste/Run.ps1", f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI skips tests/ fixtures", "tests/Run-Tests.ps1", f"$psi.{cnw} = $true", ""),
        ("AMSI catches code inside anax-ui comment block (no longer exempt)", app, block.format(dpi + f"\n$psi.{cnw} = $true"), "NIPR-AMSI"),
        ("AMSI catches code after an anax-ui comment block", app, block.format("$x = 1") + f"\n$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches code before an anax-ui comment block", app, f"$psi.{cnw} = $true\n" + block.format("$x = 1"), "NIPR-AMSI"),
        ("AMSI does not scan .py files", "scripts/tool.py", f"x = '{cnw}'", ""),
    ] + _amsi_zero_exempt_cases()


def _recon_test_cases() -> list[tuple[str, str, str, str]]:
    """Build NIPR-RECON (no reconnaissance) positive and negative unit test cases.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    found = [
        ("host test", "Test-Net" + "Connection $h -Port 443"),
        ("ping.exe", "pi" + "ng.exe $h"),
        ("ping cmd", "& PI" + "NG $h"),
        ("Win32_PingStatus", "Get-CimInstance Win32_Ping" + "Status"),
        ("Resolve-DnsName", "Resolve-Dns" + "Name $h"),
        ("System.Net.Dns", "[System.Net." + "Dns]::GetHostName()"),
        ("Net.Dns", "[Net." + "Dns]::x"),
        ("net view", "net  vi" + "ew"),
        ("net.exe view", "net.exe vi" + "ew"),
        ("arp", "ar" + "p -a"),
        ("qwinsta", "qwin" + "sta /server:x"),
        ("TcpClient", "New-Object System.Net.Sockets.Tcp" + "Client"),
        ("Get-ADComputer", "Get-AD" + "Computer -Filter *"),
        ("DirectorySearcher", "New-Object DirectoryServices.Directory" + "Searcher"),
        ("adsisearcher", "[adsi" + "searcher]'(objectClass=computer)'"),
        ("ADSI", "[AD" + "SI]'LDAP://x'"),
        ("-ComputerName", "Get-CimInstance Win32_Bios -Computer" + "Name $h"),
        ("Enter-PSSession", "Enter-PS" + "Session $h"),
    ]
    allowed = [
        ("IPGlobalProperties", "[System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().DomainName"),
        ("SocketException", "$x -is [System.Net.Sockets.SocketException]"),
        ("prose words", "$msg = 'shipping and mapping'"),
        ("PnP connect", "Connect-PnPOnline -Url $site -UseWebLogin"),
        ("COMPUTERNAME env", "$h = $env:COMPUTERNAME"),
        ("Start-Process URL", "Start-Process -FilePath $url"),
        ("local /api/ping route", "if ($path -eq '/api/ping') { $ok = $true }"),
        ("Get-AddedByHit fn", "function Get-AddedByHit { param($x) }"),
        ("Loopback TcpListener", "$tcp = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, 0)"),
    ]
    return (
        [(f"NIPR-RECON catches {name}", "engine/net.ps1", text, "NIPR-RECON") for name, text in found]
        + [(f"NIPR-RECON allows {name}", "engine/net.ps1", text, "") for name, text in allowed]
    )


def _test_cases() -> list[tuple[str, str, str, str]]:
    """Build unit test cases for all 7 DEC-NIPR invariants.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    # Construct test strings dynamically so this file stays clean of literal triggers.
    ep_bad = "-Execution" + "Policy By" + "pass -File run.ps1"
    add_type_bad = "Add-Type -Member" + "Definition '[DllImport(\"gdi32.dll\")]'"
    add_type_ok = "Add-Type -AssemblyName System.Windows.Forms"
    temp_bad = "$p = Join-Path $env:" + "TEMP 'child.ps1'; & $p"
    od_bad = "$od = Join-Path $env:USERPROFILE ('OneDrive - United " + "States Air Force')"
    site_bad = "https://usaf.dps." + "mil/sites/my-real-wing"
    site_ok = "https://usaf.dps." + "mil/sites/<site>"
    iex_bad = "Invoke-" + "Expression $cmd"
    tls_bad = "[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor " + "3072"
    hidden_no_comment = "Start-Process powershell.exe -ArgumentList '-WindowStyle " + "Hidden -File app.ps1'"
    hidden_with_comment = (
        "# SECURITY-REVIEWER: hides only the background console behind the visible WinForms GUI.\n"
        + hidden_no_comment
    )
    webclient_bad = "$wc = New-Object System.Net." + "WebClient"
    creds_bad = "$req.UseDefault" + "Credentials = $true"
    unblock_bad = "Unblock" + "-File -Path $scriptPath"
    zone_bad = "Remove-Item -Path ($scriptPath + ':Zone." + "Identifier') -Force"
    zone_read_ok = "Get-Item -Path $scriptPath -Stream 'Zone." + "Identifier' -ErrorAction SilentlyContinue"

    return (
        _pinvoke_test_cases()
        + _encoded_code_test_cases()
        + _sweep_test_cases()
        + _review_test_cases()
        + _amsi_test_cases()
        + _recon_test_cases()
        + [
        ("NIPR-1 catches Bypass in workflow", ".github/workflows/ci.yml", ep_bad, "NIPR-1"),
        ("NIPR-1 allows defensive env clear", "engine/run.ps1", "Remove-Item Env:PSExecutionPolicyPreference", ""),
        ("NIPR-1 catches Unblock-File in ps1", "engine/run.ps1", unblock_bad, "NIPR-1"),
        ("NIPR-1 catches Zone.Identifier removal", "engine/run.ps1", zone_bad, "NIPR-1"),
        ("NIPR-1 allows Zone.Identifier read-only check", "engine/run.ps1", zone_read_ok, ""),
        ("NIPR-1 skips Unblock-File in test file", "tests/Run-Tests.ps1", unblock_bad, ""),
        ("NIPR-2 catches Add-Type MemberDefinition", "engine/ui.ps1", add_type_bad, "NIPR-2"),
        ("NIPR-2 allows Add-Type AssemblyName", "engine/ui.ps1", add_type_ok, ""),
        ("NIPR-3 catches TEMP .ps1 execution", "engine/run.ps1", temp_bad, "NIPR-3"),
        ("NIPR-4 catches hardcoded OneDrive", "engine/base.ps1", od_bad, "NIPR-4"),
        ("NIPR-4 catches hardcoded site URL", "engine/base.ps1", site_bad, "NIPR-4"),
        ("NIPR-4 allows placeholder site URL", "engine/base.ps1", site_ok, ""),
        ("NIPR-5 catches Invoke-Expression", "engine/run.ps1", iex_bad, "NIPR-5"),
        ("NIPR-5 catches TLS -bor 3072", "engine/net.ps1", tls_bad, "NIPR-5"),
        ("NIPR-6 catches uncommented Hidden", "engine/run.ps1", hidden_no_comment, "NIPR-6"),
        ("NIPR-6 allows commented Hidden", "engine/run.ps1", hidden_with_comment, ""),
        ("NIPR-7 catches WebClient", "engine/net.ps1", webclient_bad, "NIPR-7"),
        ("NIPR-7 catches UseDefaultCredentials", "engine/net.ps1", creds_bad, "NIPR-7"),
    ])


def self_test() -> int:
    """Run unit tests for all 7 DEC-NIPR invariants and return 0 on pass, 1 on fail.

    Returns:
        Exit code 0 on pass, 1 on any test failure.
    """
    cases = _test_cases()
    failed = 0
    for label, rel, content, expect in cases:
        found = scan_text(rel, content)
        ok = (not found) if not expect else any(expect in line for line in found)
        failed += not ok
        print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": {found}"))

    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "sample.ps1"
        p.write_text("-Execution" + "Policy By" + "pass -File run.ps1\n", encoding="utf-8")
        found = scan_repo(pathlib.Path(tmp), [str(p)])
        ok = any("NIPR-1" in line for line in found)
        failed += not ok
        print(("ok   " if ok else "FAIL ") + "scan_repo scans explicit path")

    print("NIPR GUARD TEST PASS" if not failed else "NIPR GUARD TEST FAIL")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run either self-test or repository scan.

    Args:
        argv: optional CLI argument list string items.

    Returns:
        Exit code: 0 on pass or clean scan, 1 on failure or violations.
    """
    parser = argparse.ArgumentParser(description="NIPR code-safety guard (DEC-NIPR)")
    parser.add_argument("--test", action="store_true", help="run self-test")
    parser.add_argument("--root", type=pathlib.Path, default=ROOT, help="repository root to scan")
    parser.add_argument("paths", nargs="*", help="optional explicit file paths to scan")
    args = parser.parse_args(argv)
    if args.test:
        return self_test()
    findings = scan_repo(args.root, args.paths or None)
    for line in findings:
        print(line)
    print("NIPR GUARD PASS" if not findings else f"NIPR GUARD FAIL ({len(findings)} findings)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
