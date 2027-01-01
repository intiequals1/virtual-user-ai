# POC with Triggers

This is a minimal, implementation-oriented proof of concept for the **Virtual User** product.

The goal of this POC is to validate the trigger architecture before and during connection to real meeting-platform adapters.

## What it demonstrates

- a unified `TriggerRouter`
- three trigger types:
  - push-to-talk
  - wake-word
  - chat trigger
- a configurable `PolicyEngine`
- a `SessionOrchestrator`
- a mock meeting adapter with audio/chat fallback
- a Webex-oriented adapter
- a local media worker + TTS injection service
- audit logging for accepted and rejected events

## What it does not yet do

- join a real Teams, Zoom, Google Meet, or Webex meeting with production credentials
- stream real STT
- use a production LLM
- persist to Postgres/Redis
- inject directly into a real OS-level virtual microphone

## Run the original trigger POC

```bash
cd product/system/poc_with_triggers
python run_poc.py
```

## Run the media worker

```bash
cd product/system/poc_with_triggers
python run_media_worker.py
```

## Run the Webex media demo

```bash
cd product/system/poc_with_triggers
python run_webex_media_demo.py
```

## Expected media demo behavior

- starts a local media worker service
- joins a Webex demo link through the adapter abstraction
- accepts push-to-talk, wake-word, and chat events
- synthesizes a WAV artifact for audio responses
- spools the artifact into a `virtual_mic_outbox` as the stand-in for real injection
- preserves chat fallback if audio delivery fails

## Next steps

- swap the tone-based TTS provider for a real cloud or local voice provider
- replace file-spool injection with a real virtual-device writer
- connect browser/runtime audio device selection to the same target device identifier
- wire Webex meeting chat to a real room/message mapping

## Run the real local TTS + FFmpeg injection demo

```bash
cd product/system/poc_with_triggers
python run_real_tts_injection_demo.py
```

## Real media worker configuration

A real local configuration example is available at:

```bash
config/media_worker_real.example.json
```

It uses:
- `espeak-cli` for spoken WAV generation
- `ffmpeg` for streaming to a target device

Supported `target_device` forms:
- `pulse:<sink_name>`
- `alsa:<device_spec>`
- `file:<path.wav>`
- `null`

## Detect host audio devices

```bash
cd product/system/poc_with_triggers
python run_detect_audio_devices.py
```

This writes a host audio report into `runtime_data/device_reports/latest_device_report.json`.

## Media worker device endpoints

When the media worker is running, it now supports:

- `GET /devices`
- `GET /devices/save`

These endpoints expose or persist the same runtime device detection used for target selection.

## Configure FFmpeg injection target

Example config:

```json
{
  "injector": "ffmpeg",
  "default_target_device": "file:virtual_mic_capture.wav"
}
```

Replace the target later with a real host sink such as `pulse:<sink_name>` or `alsa:<device_spec>`.
