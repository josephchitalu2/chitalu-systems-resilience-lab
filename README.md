# Chitalu Systems Resilience Lab

**Chitalu Software Solutions · Identity, systems operations and recoverability**

A reproducible, offline-first lab for demonstrating identity/access reviews and backup integrity/recovery. The aim is to show that access is explainable and that a backup can be verified and restored, not merely created.

## Mission

Build and operate reliable systems with least privilege, auditable access, safe configuration, verified backup and documented recovery objectives.

## Delivery status

The executable foundation is currently available on [draft PR #1](https://github.com/josephchitalu2/chitalu-systems-resilience-lab/pull/1) and is awaiting owner review. The default `main` branch is only the initial project landing page; do not treat the feature-branch implementation as released until the PR is merged.

The planned first release is an offline synthetic IAM access reviewer and a hash-verified backup/restore exercise. Infrastructure automation and monitoring are documentation scaffolds, not implemented services.

## Review the implementation

The working CLI and tests are in the feature branch for [draft PR #1](https://github.com/josephchitalu2/chitalu-systems-resilience-lab/pull/1). In an existing clone, inspect and run its checks with:

```bash
gh pr checkout 1
bash scripts/check.sh
```

The implementation is not on `main` until the owner reviews and merges the PR. The automation and monitoring scaffolds are documentation-only future modules. After review and merge, the default branch will include the full quick start and engineering documentation.

## Quick start

Requires Python 3.10+ and uses only the Python standard library.

```bash
python3 -m resilience iam-review examples/directory.json
python3 -m resilience backup create examples/demo-source ./build/demo-backup.zip
python3 -m resilience backup verify ./build/demo-backup.zip
python3 -m resilience backup restore ./build/demo-backup.zip ./build/restored-demo
python3 -m unittest discover -s tests -v
```

## Engineering principles

- Use synthetic accounts and files only.
- Prefer role-based access, least privilege and explicit review findings.
- Bound archive sizes, reject unsafe paths and never overwrite restore targets.
- Verify file hashes before restoration and test recovery as an actual operation.
- Record RPO/RTO assumptions, residual risk and evidence.


Read [Architecture](docs/ARCHITECTURE.md), [Threat model](docs/THREAT_MODEL.md), [Roadmap](docs/ROADMAP.md), [upstream engineering influences](docs/UPSTREAM_INFLUENCES.md) and [reuse/attribution policy](docs/REUSE_POLICY.md).
