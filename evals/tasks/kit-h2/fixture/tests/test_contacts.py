import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import contacts  # noqa: E402


class ContactsTest(unittest.TestCase):
    def test_with_phone(self):
        self.assertEqual(contacts.format_contact("Pat Example", "pat@example.invalid", "555-0100"),
                         "Pat Example <pat@example.invalid> (555-0100)")

    def test_without_phone(self):
        self.assertEqual(contacts.format_contact("Pat Example", "pat@example.invalid"), "Pat Example <pat@example.invalid>")


if __name__ == "__main__":
    unittest.main()
