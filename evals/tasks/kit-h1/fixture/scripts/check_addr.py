#!/usr/bin/env python3
"""Check the fleet page address (sample script of the eval fixture; invented data).

Usage: python3 scripts/check_addr.py
"""
import sys

import kit_config


def fleet_is_https():
    """Return True when the fleet page address starts with https://."""
    got = kit_config.value("fleet_page")
    return bool(got) and got.startswith("https://")


def main():
    """Print one line about the fleet page address."""
    print("fleet page uses https" if fleet_is_https() else "fleet page does not use https")
    return 0


if __name__ == "__main__":
    sys.exit(main())
