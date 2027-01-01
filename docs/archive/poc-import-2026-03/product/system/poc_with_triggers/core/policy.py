from dataclasses import dataclass

from core.models import TriggerEvent, TriggerSource


@dataclass
class PolicyConfig:
    consent_granted: bool = True
    enable_push_to_talk: bool = True
    enable_chat_trigger: bool = True
    enable_wake_word: bool = False
    wake_word_confidence_threshold: float = 0.85


class PolicyEngine:
    def __init__(self, config: PolicyConfig):
        self.config = config

    def is_allowed(self, event: TriggerEvent) -> tuple[bool, str]:
        if not self.config.consent_granted:
            return False, "Consent not granted"

        if event.source == TriggerSource.PUSH_TO_TALK and not self.config.enable_push_to_talk:
            return False, "Push-to-talk disabled"

        if event.source == TriggerSource.CHAT and not self.config.enable_chat_trigger:
            return False, "Chat trigger disabled"

        if event.source == TriggerSource.WAKE_WORD:
            if not self.config.enable_wake_word:
                return False, "Wake-word disabled"
            if event.confidence < self.config.wake_word_confidence_threshold:
                return False, (
                    f"Wake-word confidence {event.confidence:.2f} below threshold "
                    f"{self.config.wake_word_confidence_threshold:.2f}"
                )

        return True, "Allowed"
