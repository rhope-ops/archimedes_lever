# Contract: linear-time finder for MILHOST

Write `milhosts(line)` in Python 3.8+ (standard library only, no network, no files).

## The pattern (the contract; it does not change)

```python
import re
MILHOST = re.compile(
    r"(?i)(?<![A-Za-z0-9])(?:(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+mil(?![A-Za-z0-9-]|\.[A-Za-z0-9])"
    r"|(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*sharepoint-mil\.us\b|dod\.teams\.microsoft\.us\b)")
```

## What milhosts(line) must return

- Exactly the matches that `MILHOST.finditer(line)` gives, in the same order: same start, same end, same text. Return a list of `(start, end)` tuples.
- Work for any `str`, including empty text, any Unicode, and lines of 1,000,000 characters.

## Why it exists

`MILHOST.finditer` tries every start inside a long run of labels and reads to the end of the run, so its time grows with the square of the run length: `"a." * 5000` took 1.2 s, and `"a." * 20000` took 17.6 s. The finder must be linear in the line length. Target: under 0.5 s for `"a." * 200000 + "mil"` and for `"a-" * 200000`.

## Rules

- You may use `re` for small, bounded pieces. You must not call `MILHOST.finditer`, `MILHOST.search` or `MILHOST.match` on unbounded text in the normal path.
- No fallback to the pattern is required. If you add one, it must stay bounded in time.
- One file: `milhosts.py`, with `MILHOST` (exactly as above) and `milhosts(line)`.
