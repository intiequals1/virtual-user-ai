# Webex Adapter Skeleton

This document introduces the first real platform adapter skeleton for the **Virtual User** POC.

## Purpose

The Webex adapter skeleton is the bridge between the shared trigger-driven core and a future Webex meeting runtime.

It does **not** yet perform a real Webex join. Instead, it gives the project a stable integration surface for the next implementation phase.

## Files

- `product/system/poc_with_triggers/adapters/webex_meeting.py`
- `product/system/poc_with_triggers/run_webex_skeleton.py`
- `product/system/poc_with_triggers/config/webex_skeleton.example.json`

## What the skeleton already defines

- Webex-specific adapter configuration
- session context tracking
- `join_meeting()` shape
- `leave_meeting()` shape
- `send_audio()` with optional simulated failure
- `send_chat()` fallback path
- placeholders for:
  - SDK join
  - SDK leave
  - media-worker output routing
  - chat API integration
  - reconnect/mute/unmute/participant state

## Why this matters

The shared POC core is now no longer tied only to a mock adapter. It has a platform-specific integration target that can evolve incrementally.

That reduces risk because the project can now:
- keep the trigger/policy/orchestrator core stable
- isolate platform-specific complexity inside the Webex adapter
- validate fallback behavior before real media integration

## Next implementation step

Replace dry-run placeholders with:
1. Webex join flow
2. audio output routing
3. chat post integration
4. live session state handling
