import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class CliTests(unittest.TestCase):
    def test_iam_review_command_emits_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "directory.json"
            fixture.write_text(json.dumps({
                "version": 1, "privileged_permissions": ["admin"],
                "groups": {}, "users": [{"username": "demo.user", "active": True,
                "groups": [], "direct_permissions": ["admin"], "last_login_days_ago": 2}]
            }), encoding="utf-8")
            result = subprocess.run([sys.executable, "-m", "resilience", "iam-review", str(fixture)],
                                    cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["findings"], 2)

if __name__ == "__main__":
    unittest.main()
