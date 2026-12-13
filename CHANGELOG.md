# Changelog

## Unreleased

- Enforced strict integer version fields in backup manifests and directory snapshots; Boolean, float, string and null versions are rejected.
- Added a shared 16-level JSON nesting bound with pre-parse checks in backup and IAM review.
- Converted JSON parser recursion failures into bounded backup and snapshot errors.
- Enforced the manifest byte limit during backup creation as well as verification.
- Added regression tests for version, nesting, recursion and manifest-size handling.
- Added synthetic least-privilege directory snapshot review.
- Added bounded ZIP backup creation, manifest SHA-256 verification and safe restore drills.
- Added CLI, synthetic fixtures and automated tests.
- Added architecture, threat model, staged roadmap, attribution register and future automation/monitoring scaffolds.
