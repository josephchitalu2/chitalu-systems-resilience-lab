# Contributing

1. State the operational problem, users and acceptance criteria.
2. Create a task branch from the latest main; do not commit directly to main.
3. Use synthetic accounts, directory records and files only.
4. Add negative tests for malformed input, denied access, corruption and failure paths.
5. Run:

```bash
python -m compileall -q resilience tests
python -m unittest discover -s tests -v
git diff --check
```

6. Describe security implications, limitations and rollback/recovery steps in the PR.
7. Follow [the upstream reuse policy](docs/REUSE_POLICY.md).
