import json
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import resilience.backup as backup_module
from resilience.backup import BackupError, create_backup, restore_backup, verify_backup

class BackupTests(unittest.TestCase):
    def test_create_verify_and_restore_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "hello.txt").write_text("synthetic evidence\n", encoding="utf-8")
            (source / "nested").mkdir()
            (source / "nested" / "facts.json").write_text('{"safe":true}', encoding="utf-8")
            archive = root / "backup.zip"
            created = create_backup(str(source), str(archive))
            self.assertEqual(created["files"], 2)
            self.assertEqual(stat.S_IMODE(archive.stat().st_mode), 0o600)
            verified = verify_backup(str(archive))
            self.assertTrue(verified["verified"])
            destination = root / "restored"
            restored = restore_backup(str(archive), str(destination))
            self.assertTrue(restored["restored"])
            self.assertEqual((destination / "hello.txt").read_text(encoding="utf-8"), "synthetic evidence\n")
            self.assertEqual((destination / "nested" / "facts.json").read_text(encoding="utf-8"), '{"safe":true}')

    def test_refuses_to_overwrite_backup_or_restore_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "x.txt").write_text("x", encoding="utf-8")
            archive = root / "backup.zip"
            create_backup(str(source), str(archive))
            with self.assertRaises(BackupError):
                create_backup(str(source), str(archive))
            destination = root / "restore"
            destination.mkdir()
            with self.assertRaises(BackupError):
                restore_backup(str(archive), str(destination))

    def test_rejects_symlink_source_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            target = root / "target.txt"
            target.write_text("outside", encoding="utf-8")
            (source / "link.txt").symlink_to(target)
            with self.assertRaises(BackupError):
                create_backup(str(source), str(root / "backup.zip"))

    def test_detects_corrupt_payload_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "proof.txt").write_text("original", encoding="utf-8")
            archive = root / "backup.zip"
            create_backup(str(source), str(archive))
            replacement = root / "tampered.zip"
            with zipfile.ZipFile(archive, "r") as src, zipfile.ZipFile(replacement, "w") as dst:
                for info in src.infolist():
                    data = src.read(info.filename)
                    if info.filename == "proof.txt":
                        data = b"altered"
                    dst.writestr(info.filename, data)
            with self.assertRaises(BackupError):
                verify_backup(str(replacement))


    def test_rejects_symlink_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "proof.txt").write_text("safe", encoding="utf-8")
            archive = root / "backup.zip"
            create_backup(str(source), str(archive))
            link = root / "backup-link.zip"
            link.symlink_to(archive)
            with self.assertRaises(BackupError):
                verify_backup(str(link))

    def test_rejects_boolean_schema_version_in_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "bad-version.zip"
            manifest = {
                "format": "chitalu-systems-resilience-backup",
                "version": True,
                "created_at": "synthetic",
                "files": [{"path": "proof.txt", "size": 1,
                           "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"}]
            }
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("proof.txt", b"x")
                zf.writestr("MANIFEST.json", json.dumps(manifest))
            with self.assertRaises(BackupError):
                verify_backup(str(archive))

    def test_rejects_non_integer_schema_versions_in_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for index, version in enumerate((1.0, "1", None, [1])):
                archive = root / f"bad-version-{index}.zip"
                manifest = {
                    "format": "chitalu-systems-resilience-backup",
                    "version": version,
                    "created_at": "synthetic",
                    "files": [],
                }
                with zipfile.ZipFile(archive, "w") as zf:
                    zf.writestr("MANIFEST.json", json.dumps(manifest))
                with self.assertRaises(BackupError):
                    verify_backup(str(archive))

    def test_rejects_deeply_nested_manifest_before_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "nested.zip"
            manifest = '{"nested":' + "[" * 17 + "]" * 17 + "}"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("MANIFEST.json", manifest)
            with self.assertRaises(BackupError):
                verify_backup(str(archive))

    def test_translates_recursion_error_from_manifest_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "recursive.zip"
            manifest = {
                "format": "chitalu-systems-resilience-backup",
                "version": 1,
                "created_at": "synthetic",
                "files": [{"path": "proof.txt", "size": 1, "sha256":
                           "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"}],
            }
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("proof.txt", b"x")
                zf.writestr("MANIFEST.json", json.dumps(manifest))
            with mock.patch.object(backup_module.json, "loads", side_effect=RecursionError("forced")):
                with self.assertRaises(BackupError) as caught:
                    verify_backup(str(archive))
            self.assertIn("nesting limit", str(caught.exception))

    def test_enforces_manifest_size_during_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "proof.txt").write_text("safe", encoding="utf-8")
            archive = root / "backup.zip"
            with mock.patch.object(backup_module, "MAX_MANIFEST_BYTES", 16):
                with self.assertRaises(BackupError):
                    create_backup(str(source), str(archive))
            self.assertFalse(archive.exists())

    def test_rejects_path_traversal_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "unsafe.zip"
            manifest = {
                "format": "chitalu-systems-resilience-backup",
                "version": 1,
                "created_at": "synthetic",
                "files": [{"path": "../escape.txt", "size": 1,
                           "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"}]
            }
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../escape.txt", b"x")
                zf.writestr("MANIFEST.json", json.dumps(manifest))
            with self.assertRaises(BackupError):
                verify_backup(str(archive))

if __name__ == "__main__":
    unittest.main()
