from core.models import AuditRecord, OutputMode, SessionState


class SessionOrchestrator:
    def __init__(self, router, dialogue_manager, adapter):
        self.router = router
        self.dialogue_manager = dialogue_manager
        self.adapter = adapter
        self.state = SessionState.SCHEDULED
        self.audit_log: list[AuditRecord] = []

    def run(self, max_cycles: int = 10):
        self.state = SessionState.JOINING
        self.adapter.join_meeting("mock://meeting-link")
        self.state = SessionState.JOINED

        cycles = 0
        while cycles < max_cycles:
            self.state = SessionState.LISTENING
            event, audit = self.router.poll()
            if audit is not None:
                self.audit_log.append(audit)
            if event is None:
                cycles += 1
                continue

            self.state = SessionState.RESPONDING
            response = self.dialogue_manager.generate_response(event)

            sent_via_audio = False
            if response.mode == OutputMode.AUDIO:
                sent_via_audio = self.adapter.send_audio(response.text)

            if not sent_via_audio:
                response.mode = OutputMode.CHAT
                response.text = f"[audio-fallback] {response.text}"
                self.adapter.send_chat(response.text)

            self.audit_log.append(
                AuditRecord(
                    status="responded",
                    source=event.source.value,
                    user_id=event.user_id,
                    detail=f"Delivered via {response.mode.value}: {response.reason}",
                )
            )
            cycles += 1

        self.state = SessionState.ENDED
        self.adapter.leave_meeting()
        self.state = SessionState.ARCHIVED

    def print_audit_log(self):
        print("\nAUDIT LOG")
        print("=" * 72)
        for item in self.audit_log:
            print(f"{item.timestamp.isoformat()} | {item.status:<9} | {item.source:<14} | {item.detail}")
