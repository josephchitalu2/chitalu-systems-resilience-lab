# Architecture

## Current executable foundation

```text
Synthetic directory JSON -> bounded parser -> effective permission calculation -> prioritised review findings
Source directory -> bounded regular-file intake -> ZIP + SHA-256 manifest
ZIP -> structure/path/size/hash verification -> safe non-overwriting restore drill
```

The tools use only Python's standard library and local synthetic inputs.

## Future systems integration

- IAM: a future lab integration may stand up FreeIPA or an alternative provider on separate capable hardware. The present reviewer remains a read-only snapshot analyser.
- Backup: future versions may compare retention/snapshot strategies and encrypted repositories. The current ZIP format is a training format only.
- Automation: see [automation scaffold](../resilience/automation/README.md).
- Monitoring: see [monitoring scaffold](../resilience/monitoring/README.md).

## Trust boundaries

Input JSON, source directory entries and backup archives are untrusted. The current programs do not query external directory services, connect to remote storage or transmit telemetry.
