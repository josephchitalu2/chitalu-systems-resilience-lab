"""Bounded ZIP backup creation, integrity verification and non-overwriting restore drills."""
from __future__ import annotations
import hashlib
import json
import os
import shutil
import stat
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from . import json_bounds

FORMAT = "chitalu-systems-resilience-backup"
MANIFEST_NAME = "MANIFEST.json"
MAX_FILES = 5_000
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 128 * 1024 * 1024
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ARCHIVE_BYTES = 160 * 1024 * 1024
EXCLUDED_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", "node_modules"}

class BackupError(ValueError):
    """Invalid, unsafe or unverifiable backup operation."""

def _safe_member_name(name: str) -> str:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise BackupError("Archive contains an unsafe path.")
    if name.startswith("/") or any(part in {"", ".", ".."} for part in name.split("/")):
        raise BackupError("Archive contains an unsafe path.")
    path = PurePosixPath(name)
    if path.is_absolute() or path.as_posix() != name:
        raise BackupError("Archive contains a non-canonical path.")
    return name

def _read_regular_file(path: Path) -> bytes:
    try:
        before_path = path.lstat()
    except OSError as exc:
        raise BackupError(f"Could not inspect source file: {path.name}") from exc
    if not stat.S_ISREG(before_path.st_mode):
        raise BackupError(f"Source contains a symlink or non-regular file: {path.name}")
    if before_path.st_size > MAX_FILE_BYTES:
        raise BackupError(f"Source file exceeds {MAX_FILE_BYTES} bytes: {path.name}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise BackupError(f"Could not safely open source file: {path.name}") from exc
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or (before.st_dev, before.st_ino) != (before_path.st_dev, before_path.st_ino):
            raise BackupError(f"Source file changed before reading: {path.name}")
        if before.st_size > MAX_FILE_BYTES:
            raise BackupError(f"Source file exceeds {MAX_FILE_BYTES} bytes: {path.name}")
        chunks, total = [], 0
        while True:
            chunk = os.read(fd, min(1024 * 1024, MAX_FILE_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_FILE_BYTES:
                raise BackupError(f"Source file exceeds {MAX_FILE_BYTES} bytes: {path.name}")
            chunks.append(chunk)
        after = os.fstat(fd)
        before_id = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        after_id = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        if before_id != after_id or total != after.st_size:
            raise BackupError(f"Source file changed during read: {path.name}")
        return b"".join(chunks)
    finally:
        os.close(fd)

def _collect_source(source: Path) -> list[tuple[str, bytes, str]]:
    try:
        source_stat = source.lstat()
    except OSError as exc:
        raise BackupError("Source directory could not be inspected.") from exc
    if not stat.S_ISDIR(source_stat.st_mode):
        raise BackupError("Source must be a real directory, not a symlink or file.")
    root = source.resolve()
    entries: list[tuple[str, bytes, str]] = []
    total_bytes = 0
    def walk_error(error: OSError) -> None:
        raise BackupError(f"Could not enumerate source directory: {error}") from error
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False, onerror=walk_error):
        current_path = Path(current)
        kept = []
        for directory in sorted(directories):
            candidate = current_path / directory
            if candidate.is_symlink():
                raise BackupError(f"Source contains a symbolic-link directory: {candidate.name}")
            if directory not in EXCLUDED_DIRS:
                kept.append(directory)
        directories[:] = kept
        for filename in sorted(filenames):
            path = current_path / filename
            if filename == MANIFEST_NAME:
                raise BackupError(f"Source file name {MANIFEST_NAME} is reserved.")
            relative = path.relative_to(root).as_posix()
            _safe_member_name(relative)
            data = _read_regular_file(path)
            total_bytes += len(data)
            if total_bytes > MAX_TOTAL_BYTES:
                raise BackupError(f"Source exceeds the {MAX_TOTAL_BYTES}-byte total limit.")
            entries.append((relative, data, hashlib.sha256(data).hexdigest()))
            if len(entries) > MAX_FILES:
                raise BackupError(f"Source exceeds the {MAX_FILES}-file limit.")
    if not entries:
        raise BackupError("Source directory contains no eligible files.")
    return entries

def create_backup(source_dir: str, archive_path: str) -> dict[str, Any]:
    """Create a new ZIP archive; existing output is never overwritten."""
    source = Path(source_dir).absolute()
    output = Path(archive_path).absolute()
    resolved_output = output.parent.resolve() / output.name
    try:
        resolved_output.relative_to(source.resolve())
    except ValueError:
        pass
    else:
        raise BackupError("Backup archive must be outside the source directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    entries = _collect_source(source)
    total = sum(len(data) for _, data, _ in entries)
    manifest = {
        "format": FORMAT,
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": [{"path": name, "size": len(data), "sha256": digest}
                  for name, data, digest in entries],
    }
    manifest_bytes = json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8")
    if len(manifest_bytes) > MAX_MANIFEST_BYTES:
        raise BackupError(f"Backup manifest exceeds the {MAX_MANIFEST_BYTES}-byte limit.")
    created = False
    try:
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        created = True
        with os.fdopen(fd, "w+b") as stream:
            with zipfile.ZipFile(stream, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                for name, data, _ in entries:
                    archive.writestr(name, data)
                archive.writestr(MANIFEST_NAME, manifest_bytes)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        raise BackupError("Backup output already exists; refusing to overwrite it.")
    except Exception as exc:
        if created:
            try:
                output.unlink(missing_ok=True)
            except OSError:
                pass
        if isinstance(exc, BackupError):
            raise
        raise BackupError(f"Could not create backup archive: {exc}") from exc
    return {"archive": str(output), "files": len(entries), "total_bytes": total,
            "sha256": _hash_file(output), "permissions": "0600"}

def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BackupError(f"Manifest contains duplicate JSON key: {key}")
        result[key] = value
    return result

def _load_verified_archive(path_text: str) -> tuple[dict[str, Any], dict[str, bytes], str]:
    """Read one bounded archive through a no-follow file descriptor."""
    path = Path(path_text)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise BackupError("Backup archive could not be safely opened.") from exc

    try:
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise BackupError("Backup archive must be a regular file, not a symlink.")
            if before.st_size > MAX_ARCHIVE_BYTES:
                raise BackupError(f"Backup archive exceeds {MAX_ARCHIVE_BYTES} bytes.")

            try:
                with zipfile.ZipFile(stream, "r") as archive:
                    infos = archive.infolist()
                    if not infos or len(infos) > MAX_FILES + 1:
                        raise BackupError("Archive has an invalid number of entries.")
                    by_name = {}
                    for info in infos:
                        name = _safe_member_name(info.filename)
                        if name in by_name or info.is_dir():
                            raise BackupError("Archive has duplicate entries or directory records.")
                        mode = info.external_attr >> 16
                        file_type = stat.S_IFMT(mode)
                        if file_type == stat.S_IFLNK or (file_type and file_type != stat.S_IFREG):
                            raise BackupError("Archive contains a non-regular file entry.")
                        if info.flag_bits & 0x1:
                            raise BackupError("Encrypted archive members are not supported.")
                        by_name[name] = info
                    if MANIFEST_NAME not in by_name:
                        raise BackupError("Archive manifest is missing.")
                    manifest_info = by_name[MANIFEST_NAME]
                    if manifest_info.file_size > MAX_MANIFEST_BYTES:
                        raise BackupError("Archive manifest is too large.")
                    manifest_text = archive.read(manifest_info).decode("utf-8")
                    try:
                        json_bounds.check_depth(manifest_text)
                    except json_bounds.JsonBoundsError as exc:
                        raise BackupError(str(exc)) from exc
                    try:
                        manifest = json.loads(
                            manifest_text,
                            object_pairs_hook=_no_duplicate_keys,
                            parse_constant=lambda value: (_ for _ in ()).throw(BackupError(f"Invalid JSON constant: {value}")),
                        )
                    except RecursionError as exc:
                        raise BackupError("Archive manifest exceeds the JSON nesting limit.") from exc
                    if not isinstance(manifest, dict) or set(manifest) != {"format", "version", "created_at", "files"}:
                        raise BackupError("Archive manifest has an invalid structure.")
                    version = manifest["version"]
                    if manifest["format"] != FORMAT or type(version) is not int or version != 1:
                        raise BackupError("Archive format or version is unsupported.")
                    if not isinstance(manifest["created_at"], str) or not manifest["created_at"]:
                        raise BackupError("Archive creation timestamp is invalid.")
                    records = manifest["files"]
                    if not isinstance(records, list) or not 1 <= len(records) <= MAX_FILES:
                        raise BackupError("Archive manifest has an invalid file list.")
                    expected = {}
                    total = 0
                    for record in records:
                        if not isinstance(record, dict) or set(record) != {"path", "size", "sha256"}:
                            raise BackupError("Archive manifest contains an invalid file record.")
                        name = _safe_member_name(record["path"])
                        size, digest = record["size"], record["sha256"]
                        if name == MANIFEST_NAME or name in expected:
                            raise BackupError("Archive manifest contains a reserved or duplicate path.")
                        if isinstance(size, bool) or not isinstance(size, int) or not 0 <= size <= MAX_FILE_BYTES:
                            raise BackupError(f"Invalid file size in manifest: {name}")
                        if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                            raise BackupError(f"Invalid SHA-256 in manifest: {name}")
                        total += size
                        if total > MAX_TOTAL_BYTES:
                            raise BackupError("Archive exceeds the total uncompressed byte limit.")
                        expected[name] = (size, digest)
                    if set(by_name) != set(expected) | {MANIFEST_NAME}:
                        raise BackupError("Archive contents do not match the manifest.")
                    payloads = {}
                    for name, (size, digest) in expected.items():
                        info = by_name[name]
                        if info.file_size != size or info.file_size > MAX_FILE_BYTES:
                            raise BackupError(f"Archive size does not match manifest: {name}")
                        data = archive.read(info)
                        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                            raise BackupError(f"SHA-256 verification failed: {name}")
                        payloads[name] = data
            except (zipfile.BadZipFile, UnicodeError, json.JSONDecodeError, KeyError, RuntimeError) as exc:
                if isinstance(exc, BackupError):
                    raise
                raise BackupError(f"Could not verify backup archive: {exc}") from exc

            # Hash the same file descriptor used for verification, not a path
            # that could be swapped after validation.
            stream.seek(0)
            archive_digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                archive_digest.update(chunk)
            after = os.fstat(stream.fileno())
            before_id = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            after_id = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
            if before_id != after_id:
                raise BackupError("Backup archive changed while being verified.")
            return manifest, payloads, archive_digest.hexdigest()
    except OSError as exc:
        raise BackupError(f"Could not read backup archive safely: {exc}") from exc

def verify_backup(archive_path: str) -> dict[str, Any]:
    manifest, payloads, archive_digest = _load_verified_archive(archive_path)
    return {
        "verified": True,
        "files": len(payloads),
        "total_bytes": sum(len(data) for data in payloads.values()),
        "created_at": manifest["created_at"],
        "archive_sha256": archive_digest,
    }

def restore_backup(archive_path: str, destination_dir: str) -> dict[str, Any]:
    """Verify the archive first, then restore into a new non-existing directory."""
    _, payloads, _ = _load_verified_archive(archive_path)
    destination = Path(destination_dir).absolute()
    if destination.exists() or destination.is_symlink():
        raise BackupError("Restore destination already exists; refusing to overwrite it.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        destination.mkdir(exist_ok=False)
        for name, data in sorted(payloads.items()):
            relative = PurePosixPath(_safe_member_name(name))
            target = destination.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
        return {"restored": True, "destination": str(destination), "files": len(payloads)}
    except Exception as exc:
        if destination.exists() and destination.is_dir() and not destination.is_symlink():
            shutil.rmtree(destination, ignore_errors=True)
        if isinstance(exc, BackupError):
            raise
        raise BackupError(f"Restore failed: {exc}") from exc
