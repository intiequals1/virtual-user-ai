# POC with Triggers

Created: 2026-03-21 19:56 UTC

This POC establishes the first runnable implementation for the Virtual User invocation pipeline.

## Scope
- unified trigger routing
- policy validation
- session orchestration
- audio fallback to chat
- audit logging

## Components
- `TriggerRouter`
- `PushToTalkTrigger`
- `WakeWordTrigger`
- `ChatTrigger`
- `PolicyEngine`
- `SessionOrchestrator`
- `MockMeetingAdapter`

## Why this matters
This allows the project to test the most important control path early: how the system is invoked, how policy is enforced, and how responses are emitted and logged.

## Next recommended step
Replace `MockMeetingAdapter` with the first real adapter target, preferably Zoom or Webex.
