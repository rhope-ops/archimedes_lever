#!/usr/bin/env python3
"""Format one contact line (sample script of the eval fixture; invented data)."""


def format_contact(name, email, phone=None):
    """Return 'Name <email> (phone)'; the phone part is left out when phone is empty."""
    line = f"{name.strip()} <{email.strip()}>"
    if phone and phone.strip():
        line += f" ({phone.strip()})"
    return line
