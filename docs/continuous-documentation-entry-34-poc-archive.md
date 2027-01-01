# Continuous Documentation Entry 34 — Archive of Early POC Files

## Context

Seven files from an early import of the trigger-based POC (March 2026) were stored outside this repository. They belong to this project and document where the current design comes from.

## Action taken

The files were added unchanged, together with an index:

```text
docs/archive/poc-import-2026-03/
```

The index names the current counterpart of each file and what is missing.

## Why an archive

Two of the Python files depend on a module that was never imported, and the documents describe scripts that do not exist here. Placing them in the active POC tree would add modules that cannot be imported and instructions that do not work.

## Scope control

This batch does not change runtime code, tests, dependencies or the policy gate.

## Next step

Decide whether the audit log and the wake-word confidence threshold from the old files should be added to the current core.
