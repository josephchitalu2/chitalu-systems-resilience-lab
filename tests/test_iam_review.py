import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import resilience.iam_review as iam_module
from resilience.iam_review import DirectoryReviewError, review_directory, review_file

class IAMReviewTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {
            "version": 1,
            "privileged_permissions": ["directory.admin", "backup.restore"],
            "groups": {"ops": {"permissions": ["server.read", "backup.restore"]}},
            "users": [
                {"username": "jane.demo", "active": True, "groups": ["ops"],
                 "direct_permissions": [], "last_login_days_ago": 120},
                {"username": "old.demo", "active": False, "groups": ["ops"],
                 "direct_permissions": ["directory.admin"], "last_login_days_ago": 200}
            ]
        }

    def test_emits_privileged_dormant_and_disabled_account_findings(self):
        result = review_directory(self.snapshot)
        codes = {(item["username"], item["code"]) for item in result["findings"]}
        self.assertIn(("jane.demo", "PRIVILEGED_PERMISSION_REVIEW"), codes)
        self.assertIn(("jane.demo", "DORMANT_ACCOUNT_REVIEW"), codes)
        self.assertIn(("old.demo", "DISABLED_ACCOUNT_HAS_ACCESS"), codes)
        self.assertIn(("old.demo", "PRIVILEGED_PERMISSION_REVIEW"), codes)
        self.assertEqual(result["summary"]["users_reviewed"], 2)

    def test_direct_permissions_are_flagged(self):
        result = review_directory(self.snapshot)
        self.assertIn("DIRECT_PERMISSION_GRANT", {f["code"] for f in result["findings"]})

    def test_rejects_unknown_groups_duplicate_users_and_booleans_for_days(self):
        bad = dict(self.snapshot)
        bad["users"] = [dict(self.snapshot["users"][0], groups=["missing"])]
        with self.assertRaises(DirectoryReviewError):
            review_directory(bad)
        bad = dict(self.snapshot)
        bad["users"] = [self.snapshot["users"][0], self.snapshot["users"][0]]
        with self.assertRaises(DirectoryReviewError):
            review_directory(bad)
        bad = dict(self.snapshot)
        bad["users"] = [dict(self.snapshot["users"][0], last_login_days_ago=True)]
        with self.assertRaises(DirectoryReviewError):
            review_directory(bad)

    def test_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "directory.json"
            path.write_text('{"version":1,"version":1}', encoding="utf-8")
            with self.assertRaises(DirectoryReviewError):
                review_file(str(path))

    def test_rejects_non_integer_snapshot_versions(self):
        for version in (1.0, "1", True, None, [1]):
            bad = dict(self.snapshot, version=version)
            with self.assertRaises(DirectoryReviewError):
                review_directory(bad)

    def test_rejects_deeply_nested_snapshot_before_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested.json"
            path.write_text('{"nested":' + "[" * 17 + "]" * 17 + "}", encoding="utf-8")
            with self.assertRaises(DirectoryReviewError):
                review_file(str(path))

    def test_translates_recursion_error_from_snapshot_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "recursive.json"
            path.write_text(json.dumps(self.snapshot), encoding="utf-8")
            with mock.patch.object(iam_module.json, "loads", side_effect=RecursionError("forced")):
                with self.assertRaises(DirectoryReviewError) as caught:
                    review_file(str(path))
            self.assertIn("nesting limit", str(caught.exception))

    def test_rejects_symlink_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "real.json"
            target.write_text(json.dumps(self.snapshot), encoding="utf-8")
            link = root / "link.json"
            link.symlink_to(target)
            with self.assertRaises(DirectoryReviewError):
                review_file(str(link))

if __name__ == "__main__":
    unittest.main()
