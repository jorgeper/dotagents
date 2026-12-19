import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import doctor


class DoctorTest(unittest.TestCase):
    def copilot(self, skills, plugins):
        home = Path.home()
        rules = home / ".copilot" / "copilot-instructions.md"
        inventory = [{"sourcePath": str(rules), "defaultDisabled": False}]
        responses = [json.dumps(item) for item in (inventory, skills, plugins)]
        with patch("doctor.shutil.which", return_value="copilot"), \
                patch("doctor.run", side_effect=responses), patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertFalse(doctor.check("copilot", doctor.copilot, home, {"spacemonkey-review"}))
            return out.getvalue()

    def test_unrelated_reviewer_does_not_count(self):
        out = self.copilot([{"name": "code-review", "enabled": True, "source": "plugin",
                             "path": "other/skills/code-review"}], [])
        self.assertIn("copilot plugin install", out)

    def test_disabled_plugin_is_not_a_missing_install(self):
        out = self.copilot([], [{"name": "mattpocock-skills", "enabled": False}])
        self.assertIn("plugin disabled", out)
        self.assertNotIn("plugin install", out)

    def test_timeout_is_not_a_missing_install(self):
        with patch("doctor.shutil.which", return_value="claude"), \
                patch("doctor.run", side_effect=subprocess.TimeoutExpired("claude", 30)), \
                patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertFalse(doctor.check("claude", doctor.claude, Path.home(), set()))
            self.assertIn("UNKNOWN", out.getvalue())
            self.assertNotIn("plugin install", out.getvalue())
