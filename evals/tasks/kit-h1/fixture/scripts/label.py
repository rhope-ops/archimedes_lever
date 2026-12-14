#!/usr/bin/env python3
"""Make an upper-case label from a name (sample script of the eval fixture; invented data)."""
import text_util


def make_label(text):
    """Return the cleaned text in upper case, or UNNAMED when it is empty."""
    return (text_util.clean(text) or "unnamed").upper()
