# Archived POC files (March 2026)

Seven files from an earlier, never completed import of the trigger-based POC. They are kept here unchanged so that the origin of the current design stays traceable. **Nothing here is used at runtime.**

For current behaviour, see the [main README](../../../README.md) and `src/virtual_user_ai/`.

| File | What it is | Current counterpart |
|---|---|---|
| `docs/poc-with-triggers.md` | Goal and components of the first POC | main README |
| `docs/webex-adapter-skeleton.md` | Plan for the Webex adapter | `src/virtual_user_ai/adapters/webex_meeting.py` |
| `docs/webex-media-worker-and-tts.md` | Plan for speech output | `src/virtual_user_ai/media/` |
| `product/system/poc_with_triggers/README.md` | How to run the original POC | none, the `run_*.py` scripts were never imported |
| `product/system/poc_with_triggers/adapters/base.py` | Adapter interface | `src/virtual_user_ai/adapters/base.py` |
| `product/system/poc_with_triggers/core/orchestrator.py` | Session flow with audit log | `src/virtual_user_ai/core/session_orchestrator.py` |
| `product/system/poc_with_triggers/core/policy.py` | Trigger rules | `src/virtual_user_ai/core/policy_engine.py` |

## Before reusing anything

- `orchestrator.py` and `policy.py` cannot be imported. They need the original `core/models.py`, which is not in this repository.
- The documents name scripts and configuration files that do not exist here. Their commands will not work.
- The old `policy.py` does not check whether AI participation was disclosed or whether human control is active. The current policy engine does. Do not replace the current one with it.
- Two ideas are not in the current core: an audit log with timestamps, and a confidence threshold for the wake word.
