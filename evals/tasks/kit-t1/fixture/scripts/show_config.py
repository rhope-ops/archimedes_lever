#!/usr/bin/env python3
"""Print the kit config keys (sample script of the eval fixture; invented data).

Usage: python3 scripts/show_config.py [--json]
"""
import json
import sys

import kit_config


def render(keys=None):
    """Return a dict of key to value for the given keys (default: all kit keys)."""
    return {key: kit_config.value(key) for key in (keys or kit_config.KEYS)}


def main(argv):
    """Print the config as lines, or as sorted JSON with --json."""
    data = render()
    if "--json" in argv:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        for key in kit_config.KEYS:
            print(f"{key}: {data[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
