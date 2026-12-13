# Roadmap

## Foundation — implemented in this branch

- [x] Static synthetic directory review for effective permissions, privileged grants, disabled accounts, direct grants and dormant accounts.
- [x] Bounded local ZIP backup creation.
- [x] Manifest-based SHA-256 and size verification.
- [x] Verify-before-restore and refusal to overwrite existing destinations.
- [x] Synthetic examples, tests, CLI, threat model and upstream-reference register.

## Stage 1 — identity and system administration

- [ ] Add permission ownership and justification metadata.
- [ ] Add structured group-to-role mapping and review exceptions.
- [ ] Write a lab guide to LDAP, Kerberos, DNS and host enrollment.
- [ ] On suitable hardware, build an isolated FreeIPA or compatible directory lab and record verification evidence.

## Stage 2 — storage and resilience

- [ ] Add backup policy configuration: RPO, RTO, retention and owner.
- [ ] Add backup catalogue and historical verification records.
- [ ] Add restore acceptance tests comparing hashes and selected application-level invariants.
- [ ] Compare local, removable and remote storage threat models.
- [ ] Evaluate encryption and key recovery before any non-synthetic data is considered.

## Stage 3 — automation and monitoring

- [ ] Implement a local desired-state diff and dry-run automation exercise.
- [ ] Add idempotency tests and rollback planning.
- [ ] Implement synthetic monitoring/alert evaluation.
- [ ] Add documented metrics, thresholds, false-positive handling and incident handover.

## Release evidence

Each stage needs acceptance criteria, test results, limitations and a reproducible demonstration. Do not claim production identity integration, enterprise backup, live monitoring or disaster-recovery readiness until those capabilities have been implemented and tested in an appropriate environment.
