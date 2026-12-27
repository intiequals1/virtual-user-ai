# virtual-user-ai

## Origin and project intent
`virtual-user-ai` started as a practical effort to build a controllable AI meeting participant that can operate across multiple platforms without duplicating core logic for each platform.

The repository follows one architectural premise from the beginning:
- **one shared AI core** for trigger handling, policy decisions, orchestration, and memory
- **platform adapters** for meeting-specific behavior (Webex first in v1)

## Current repository state (as of 2026-05-28)
This repository is in a **baseline consolidation** phase.

What is true right now:
- documentation exists for scope, architecture, and execution order
- v1 boundaries are documented and intentionally constrained
- repository import is still in progress and uses explicit placeholders where implementation is not yet imported
- the baseline is now importable and smoke-testable
- the next safe step is controlled batch import, not architecture refactor

## v1 scope
### In scope (v1)
- join from a meeting link
- listen to meeting audio
- speak only when directly invoked
- fallback to chat when audio output fails
- keep session memory
- expose human mute/stop control
- keep explicit AI disclosure

### Out of scope (v1)
- autonomous interruptions
- hidden/deceptive participation
- emotion inference
- avatar/video presence
- persuasion/negotiation automation

## Architecture guardrails
- keep shared logic in `product/system/poc_with_triggers/core/`
- keep platform-specific logic in `product/system/poc_with_triggers/adapters/`
- keep media contracts separate in `product/system/poc_with_triggers/media/`
- keep placeholders explicit until real implementation is imported
- prefer small, testable import batches

## Implementation status snapshot
- **Shared core:** placeholder baseline imported for `TriggerRouter`, `PolicyEngine`, and `SessionOrchestrator`
- **Adapters:** Webex adapter placeholder baseline imported (no credential-dependent behavior implemented)
- **Media/services/host setup:** directory placeholders present for controlled follow-up imports
- **Tests:** root smoke tests and POC smoke tests pass locally
- **Documentation:** Entry 16 preserves the clean baseline-hygiene milestone; Entry 17 documents v1 MVP acceptance criteria

## Host media diagnostics CLI
A safe host-media diagnostics rendering path is available for inspecting local audio-tool boundaries without opening audio devices or routing audio.

Run:

```bash
python3 -m virtual_user_ai.media.diagnostics_cli
```

Optional deterministic platform label:

```bash
python3 -m virtual_user_ai.media.diagnostics_cli --platform darwin
```

Example output shape:

```text
Platform: darwin
Recommended media mode: file_only_audio_artifact
Reason: FFmpeg available but no host virtual microphone control detected
Capabilities:
- ffmpeg: available (...)
- pactl: missing (not found)
- pw-cli: missing (not found)
- arecord: missing (not found)
- aplay: missing (not found)
```

Safety boundary:
- the CLI performs passive diagnostics only
- it does not open audio devices
- it does not create a virtual microphone
- it does not run PulseAudio or PipeWire control commands
- it does not execute FFmpeg
- it does not add runtime dependencies

## Repository hygiene note
`test.txt` is no longer present in the local stable baseline. No deletion commit is required for that artifact.

## Next steps
1. add focused acceptance tests for push-to-talk, chat fallback, and wake-word disabled behavior
2. decide the next small v1-safe import batch
3. replace placeholders with concrete implementations incrementally
4. keep continuous documentation synchronized with every import batch
5. preserve core-vs-adapter separation and avoid architecture expansion beyond v1

## Offline installation wizard (review draft)

Windows, macOS and Linux launchers provide a local setup and a chat with document grounding. See [Offline-Wizard](docs/offline-wizard.md) for the OS/resource checks, offline package layout, local settings, limitations and acceptance tests. The external meeting adapters remain separate; this entry point does not join any meetings. Real model inference requires a pre-supplied local llama.cpp binary and GGUF model.

Native portable test packaging (24.12.2026): the new build-only pipeline creates OS-specific Windows x64 EXE, macOS Apple Silicon app and Linux x64 executable distributions with pinned local CPU inference resources and an Apache-2.0 test model. The complete package must remain together; no target download or system Python is required. Actual platform CI and local model test results, not the package name, determine readiness. See the [native package section](docs/offline-wizard.md#native-portable-testpakete--24122026).
