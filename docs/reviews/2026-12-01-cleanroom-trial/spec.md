# Hide-Site: behavior spec (clean-room)

## Signature and constraints
- One self-contained function, `Hide-Site([string]$Text, [string]$Site)`. It returns one string.
- Windows PowerShell 5.1 syntax. No Invoke-Expression, no `[scriptblock]::Create`, no network, no external modules.
- It must never throw. A null Text acts as empty text, so the result is an empty string. A null Site acts as an empty site.
- All matching is **case-insensitive**. Placeholders are always written in upper case exactly as shown, with their angle brackets.
- The function only replaces the matched text. Text around a match stays as it is (spaces, punctuation, quotes, brackets), except where a rule below says that rule takes more.

## Order of the rules (fixed; each rule runs on the output of the one before it)
1. E-mail rule: always runs.
2. Site rules: run only when Site is a non-empty string.
3. Generic rules, always run, in this order: URL, cloud tenant host, .mil host, GUID.

Because the rules run in order, an earlier placeholder can stop a later rule from matching. For example, after rule 2 a site URL no longer starts with "http", so the URL rule does not take what follows it.

## 1. E-mail rule → `<EMAIL>`
- Matches a name part, then `@` or its URL-encoded form `%40`, then a host part.
- Name part: one or more of these: letters, digits, underscore, dot, plus, equals sign, hyphen, any percent-encoded byte (a percent sign followed by two hex digits), and an apostrophe (straight `'` or typographic `’`) when it has a word character on both sides.
- The name part takes all such characters in the run. "key=svc@..." is masked as a whole, so "key=" goes too. A text such as "see.user@..." loses "see." too.
- A quote that opens the address (one with no word character before it) is not part of the match and is kept.
- Host part: a label of ASCII letters, digits or hyphens, optionally followed by more labels, each after one dot. No dot is required: "a@b" is masked.
- Percent-encoded bytes that come directly after the host are also taken ("...invalid%22" loses the "%22").
- A dot at the end of a sentence is kept. Underscores and other characters stop the host part.
- A bare "@word" with nothing before it is not masked.

## 2. Site rules (only when Site is non-empty)
a. **Whole site → `<SITE>`.** Remove all trailing slashes from Site. Then replace each occurrence of that exact text, as a plain substring with no word boundaries. Anything after it is kept: a site URL followed by "/Shared Documents/a.txt" becomes `<SITE>/Shared Documents/a.txt`.
b. Then read Site as a URL. If that fails, or the URL is not absolute (for example "fakeco"), skip the rest of step 2 silently. Rule 2a has already run, and the generic rules still run.
c. In this order:
   - **Host → `<SITE-HOST>`.** Plain substring, no word boundary, no length minimum.
   - **Path → `<SITE-PATH>`.** This is the URL path with trailing slashes removed, in the URL's own escaped form (a space shows as %20), for example "/sites/hrteam". Plain substring, no word boundary, no length minimum, so "/sites/hrteamx" becomes `<SITE-PATH>x`. Skip this rule when the path is empty or only "/".
   - **URL-encoded path → `<SITE-PATH>`.** The same path with each slash written as %2F, for example "%2Fsites%2Fhrteam". The case of the hex digits does not matter. Skip it when the path is empty.
   - **Site name → `<SITE-NAME>`.** The last path segment, for example "hrteam". Whole word only, and only if it has 3 or more characters. Skip it when the path is empty.
   - **Tenant → `<TENANT>`.** The first label of the host, for example "fakeco" from "fakeco.sharepoint.com". Whole word only, and only if it has 3 or more characters.
- Whole word: the characters on each side must not be letters, digits or underscore. Hyphens, dots, spaces, slashes and angle brackets count as boundaries, so "fakeco-my" gives `<TENANT>-my`, but "fakeco_hr" is not changed.
- The host and path rules run first, so the name and tenant rules catch only the occurrences that are left (standalone words).

## 3. Generic rules (with or without a site)
a. **URL → `<URL>`.** "http://" or "https://" and all the non-space characters after it. This takes trailing punctuation, closing brackets and quotes: "(see https://x.example.invalid/a)." becomes "(see <URL>". Not covered: ftp and other schemes, and "www." with no scheme.
b. **Cloud tenant host → `<TENANT-HOST>`.** A word that starts at a word boundary and holds letters, digits, underscores, dots or hyphens, followed by ".sharepoint", ".onmicrosoft", ".microsoftonline" or ".windows", then ".com", ".us", ".net" or ".mil", then a word boundary. At least one character must come before the service name: "fakeco.sharepoint.com" and "x.blob.core.windows.net" are masked, but a bare "sharepoint.com" is not. "fakeco.sharepoint.com.au" becomes `<TENANT-HOST>.au`.
c. **.mil host → `<HOST>`.** The same kind of word, ending in ".mil" at a word boundary: "unit.example.mil" becomes `<HOST>`, and "unit.example.mil.invalid" becomes `<HOST>.invalid`. The bare word "mil" is not masked.
d. **GUID → `<GUID>`.** Hex digits in groups of 8-4-4-4-12, joined by hyphens, with **no** word-boundary requirement. Text glued to it is kept: "guid%27<id>%27" becomes "guid%27<GUID>%27". A longer hex run in front stays: nine hex digits before the first hyphen leave the first one, so the result is "a<GUID>".

## Malformed or empty site
- Empty or null Site: only rules 1 and 3 run.
- A Site that is not an absolute URL: only rule 2a (a plain substring replacement) runs, then rules 1 and 3 as usual. Nothing throws.
- Known quirk (keep it): when the Site text is only slashes, the trimmed text is empty, so `<SITE>` goes in at every character position. When a URL Site has an empty host, the same happens with `<SITE-HOST>`. Callers are expected to pass a real "https://host/sites/name" address.

## Known limits (not masked)
- Display names, office symbols, phone numbers, user ids, computer names.
- IP addresses, UNC paths, plain hosts that do not end in .mil and are not the site host or a tenant host (for example "server.example.invalid").
- A site name or tenant shorter than 3 characters, unless it is inside the full site, host or path text.
- Placeholder clash: when the site name or tenant equals a placeholder word, such as "site", "host" or "email", rule 2 replaces that word inside placeholders that are already there. Example: `<SITE>` becomes `<<SITE-NAME>>`.

## Examples (invented values; each checked against the original on 2026-12-01: 6 of 6 match)
1. Site empty. Text: `Sent to j.doe@example.invalid (copy: a%40fakeco.onmicrosoft.com%22)`
   → `Sent to <EMAIL> (copy: <EMAIL>)`
2. Site `https://fakeco.sharepoint.com/sites/hrteam/`. Text: `Saved to https://fakeco.sharepoint.com/sites/hrteam/Shared Documents/a.txt`
   → `Saved to <SITE>/Shared Documents/a.txt`
3. Same site. Text: `List at /sites/hrteam/Lists/Tasks; group hrteam Members; tenant fakeco; other: https://fakeco.sharepoint.com/sites/finance/x`
   → `List at <SITE-PATH>/Lists/Tasks; group <SITE-NAME> Members; tenant <TENANT>; other: <URL>`
4. Same site. Text: `Item guid%27a1b2c3d4-0000-4000-8000-00000000abcd%27 in %2Fsites%2Fhrteam%2FLists`
   → `Item guid%27<GUID>%27 in <SITE-PATH>%2FLists`
5. Site `https://fakeco.example.invalid/sites/hr` (the name "hr" is too short). Text: `hr team on unit.example.mil (see https://unit.example.mil/a).`
   → `hr team on <HOST> (see <URL>`
6. Site empty. Text: `Owner 'ab'cd.admin@fakeco.example.invalid', key=svc@fakeco.example.invalid.`
   → `Owner '<EMAIL>', <EMAIL>.`
