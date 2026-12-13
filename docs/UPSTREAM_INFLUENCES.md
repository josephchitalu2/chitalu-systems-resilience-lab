# Upstream engineering influences

This repository builds small, offline teaching exercises informed by mature open-source systems. We study their architecture and operational practices; we do not claim to reimplement their complete products.

| Project | Authoritative source | Concepts studied | Our adaptation | Boundary |
|---|---|---|---|---|
| FreeIPA | https://freeipa.readthedocs.io/en/latest/ | Central identity and authentication built around directory services, Kerberos, DNS and managed host/user information. | A synthetic directory snapshot that makes access review and group-derived permissions testable without a running identity server. | No LDAP, Kerberos, SSO or live account administration is implemented. |
| Keycloak | https://www.keycloak.org/docs/latest/authorization_services/ | Role-, attribute- and resource-based authorization policy concepts. | Review group-derived and direct grants; flag privileged and dormant access for a human reviewer. | No token issuer, policy enforcement point or production identity provider. |
| restic | https://github.com/restic/restic and https://github.com/restic/restic/blob/master/LICENSE | Backup integrity, snapshots, secure defaults and reproducible builds. | A much smaller ZIP training format with a manifest, SHA-256 verification and verify-before-restore flow. | No encryption, deduplication, remote repository, retention engine or claim of parity with restic. |
| BorgBackup | https://borgbackup.readthedocs.io/en/stable/usage/check.html | Repository/archive integrity checking and explicit verification. | A separate verification step that must succeed before restoration is allowed. | No Borg repository format or Borg code is included. |
| Ansible | https://docs.ansible.com/projects/ansible/latest/getting_started/introduction.html | Declarative desired state, repeatability and idempotence. | The automation scaffold requires idempotent operations, check mode and explicit change reporting. | No remote configuration management is implemented yet. |
| Prometheus / OpenTelemetry | https://prometheus.io/docs/introduction/overview/ and https://opentelemetry.io/docs/what-is-opentelemetry/ | Metrics, alerting and vendor-neutral generation/collection/export of logs, metrics and traces. | The monitoring scaffold defines separate instrumentation, collection and alerting responsibilities. | No exporter, Prometheus server, alert manager or collector is shipped yet. |

## Design decisions learned from upstream work

- Central identity should be a service boundary, not a collection of unrelated local account scripts.
- Effective access should be derived from all applicable memberships and grants; an audit should show why a permission exists.
- Backup success requires verification and restoration evidence, not just an archive file.
- Monitoring should distinguish application instrumentation and telemetry collection from storage and visualisation backends.
- Automation should describe the desired state and be safe to repeat.

## Attribution

The listed projects and their maintainers own their respective names, code and documentation. This repository credits them as architecture and practice references. No upstream source files are intentionally copied into the initial release. If code, configuration or assets are reused later, record exact origin, version/commit and licence, preserve all mandatory notices, document modifications and review compatibility before distribution.
