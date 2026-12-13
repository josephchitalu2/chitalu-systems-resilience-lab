# Threat model

## Assets

- Accuracy and confidentiality of identity-review output.
- Integrity and recoverability of backup content.
- Availability of the local tools under malformed or oversized inputs.

## Trust boundaries and adversaries

- Directory JSON may contain malformed values, duplicate keys, unexpected group references or excessive size.
- Backup source trees may include symlinks, special files, concurrent mutations or unreadable paths.
- Backup archives may be corrupted or maliciously crafted with duplicate names, path traversal, symlinks, oversized entries or hash mismatches.
- Restore destinations may already contain user data.

## Controls in the current release

- JSON snapshots are bounded to 1 MiB, opened without following symlinks where supported, checked for regular-file type and checked for concurrent modification.
- Duplicate JSON keys and unsupported schema structures are rejected.
- Decoded JSON is scanned for structural nesting before parsing; documents deeper than the shared 16-level bound are rejected, and parser recursion failures are converted to bounded input errors.
- Backup manifest and directory snapshot version fields must be literal integers; Boolean, floating-point, string and null equivalents are rejected.
- Directory review has bounds on users, groups and permission names, and emits evidence-backed review findings.
- Backup input file count, per-file size, total size and archive size are bounded.
- Backup creation enforces the manifest byte limit before writing the archive, and archive verification enforces it again when reading.
- Symlinks and special source entries are rejected; source files are checked before and after reading.
- Archive entry names are canonicalised and path traversal, duplicate paths, special entries and encrypted entries are rejected.
- SHA-256 hashes and manifest sizes must verify before restore.
- Backup creation and restore refuse to overwrite existing paths.

## Limitations / residual risk

- The IAM reviewer only sees the supplied snapshot. It does not understand nested directory groups, dynamic policies, conditional access, resource-specific ACLs or live identity state.
- The shared 16-level JSON nesting bound is intentionally small and may reject unusual but syntactically valid documents; the documented snapshot and manifest schemas do not require deeper nesting.
- The backup format is an instructional single-file ZIP archive. It is not encrypted, remotely stored, deduplicated, append-only or independently audited.
- SHA-256 protects against accidental corruption only when the manifest is trusted. An attacker able to replace both archive and manifest can construct a self-consistent malicious archive.
- The tools do not prove that business applications are recoverable, only that included files can be restored.
- Automation and monitoring are documented scaffolds, not working controls.
- No production data, identity provider or remote system is in scope.
