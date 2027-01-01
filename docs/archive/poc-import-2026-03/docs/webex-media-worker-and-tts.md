# Webex Media Worker and TTS Injection Service

This document introduces the first runnable media-output path for the Virtual User POC.

## Purpose

The Webex adapter now has a concrete output integration path:
1. response text is sent to a local media worker
2. the media worker synthesizes a WAV artifact
3. the injector stage places that artifact into a virtual-mic outbox
4. the Webex adapter records the delivery result for audit and troubleshooting

## Why this matters

Before this step, `send_audio()` was still conceptual. Now the project has a runnable output contract that can later be upgraded without changing the shared trigger or orchestration logic.

## New Components

- `product/system/poc_with_triggers/services/media_worker_service.py`
- `product/system/poc_with_triggers/media/contracts.py`
- `product/system/poc_with_triggers/media/tts_provider.py`
- `product/system/poc_with_triggers/media/virtual_mic.py`
- `product/system/poc_with_triggers/run_media_worker.py`
- `product/system/poc_with_triggers/run_webex_media_demo.py`
- `product/system/poc_with_triggers/config/webex_media_worker.example.json`

## Current Behavior

The service uses a tone-based placeholder TTS provider so the pipeline is runnable without external API keys. The injector uses a file spool directory as a stand-in for real virtual-device injection.

That means the architecture is now tested end to end while keeping dependencies low.

## Intended Upgrade Path

Replace:
- `SimpleToneTTSProvider` with Azure / ElevenLabs / Google TTS or local model
- `FileSpoolInjector` with a real virtual-audio-device writer

Keep unchanged:
- trigger routing
- policy checks
- orchestrator behavior
- Webex adapter integration contract
