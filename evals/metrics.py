#!/usr/bin/env python3
"""Read the stream-json output of one `claude -p` run and print its numbers as one line: IN OUT TOOLS COST ERROR.

Usage:   python3 evals/metrics.py RUN.jsonl
Inputs:  the file that `claude -p --output-format stream-json --verbose` wrote.
Outputs: one line "in=<n> out=<n> tools=<n> cost=<usd> turns=<n> error=<0|1>". `in` counts input, cache-write and cache-read tokens.
         When the file holds no result event: "in=? out=? tools=<n> cost=? turns=? error=1".
Network: none.  Writes: none.  Credentials: none.
Prevents: a hand-copied number in evals/RESULTS.md
"""
import json
import sys


def main(path):
    """Print the metrics of one run file."""
    tools = 0
    result = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "assistant":
                content = (ev.get("message") or {}).get("content") or []
                tools += sum(1 for b in content if isinstance(b, dict) and b.get("type") == "tool_use")
            elif ev.get("type") == "result":
                result = ev
    if result is None:
        print(f"in=? out=? tools={tools} cost=? turns=? error=1")
        return 0
    u = result.get("usage") or {}
    tin = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    cost = result.get("total_cost_usd")
    print(f"in={tin} out={u.get('output_tokens') or 0} tools={tools} cost={cost if cost is not None else '?'} "
          f"turns={result.get('num_turns', '?')} error={1 if result.get('is_error') else 0}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else print(__doc__))
