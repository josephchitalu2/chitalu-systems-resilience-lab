# Infrastructure automation — scaffold only

**Status:** planned. No remote automation or configuration changes are implemented in this module.

## Design influences

Study Ansible's declarative playbooks, desired-state model and idempotence: https://docs.ansible.com/projects/ansible/latest/getting_started/introduction.html

## Proposed contract

A future automation task should declare:
- target inventory and explicit authorised scope;
- desired state and preconditions;
- check/dry-run mode that performs no mutations;
- an idempotent apply operation;
- structured before/after evidence;
- bounded execution time and least-privilege credentials;
- rollback or compensating action;
- tests proving that a second run makes no additional changes.

## First planned exercise

Generate a local proposed configuration for a fictional Linux server, compare it to a synthetic current-state fixture, and produce a diff. Do not SSH to or modify a real host in the initial implementation.

## Acceptance criteria

- Dry-run is the default.
- A target must be explicitly allowlisted.
- Re-running an already-applied plan produces no change.
- Invalid or incomplete inputs fail closed.
- The report records proposed changes and their risk.
