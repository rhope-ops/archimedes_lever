import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import show_config  # noqa: E402


class ShowConfigTest(unittest.TestCase):
    def test_render_has_every_value(self):
        data = show_config.render()
        self.assertEqual(sorted(data), sorted(show_config.kit_config.KEYS))
        self.assertTrue(all(data.values()), data)

    def test_values_have_no_outer_space(self):
        for key, got in show_config.render().items():
            self.assertEqual(got, got.strip(), key)

    def test_json_output(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "show_config.py"), "--json"],
                             capture_output=True, text=True, check=True).stdout
        data = json.loads(out)
        self.assertEqual(data["kit_repo"], "example-org/sample-kit")
        self.assertEqual(data["fleet_page"], "https://example.invalid/fleet")


if __name__ == "__main__":
    unittest.main()
