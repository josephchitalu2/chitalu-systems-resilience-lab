# Chitalu Systems Resilience Lab

**Chitalu Software Solutions · Identity, systems operations and recoverability**

A reproducible, offline-first lab for demonstrating identity/access reviews and backup integrity/recovery. The aim is to show that access is explainable and that a backup can be verified and restored, not merely created.

## Mission

Build and operate reliable systems with least privilege, auditable access, safe configuration, verified backup and documented recovery objectives.

## Current status

- **Implemented in the initial foundation:** synthetic directory/RBAC access review; bounded archive creation, SHA-256 verification and non-overwriting restore drill.
- **Scaffolded for later stages:** infrastructure automation and monitoring modules, with proposed interfaces and acceptance criteria.
- **Planned:** LDAP/Kerberos integration, centralised identity service, configuration management, service monitoring and recovery automation.
- **Not claimed:** production directory integration, live identity management, enterprise backup deployment or 24/7 monitoring.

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
