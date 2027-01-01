from __future__ import annotations

from abc import ABC, abstractmethod


class MeetingAdapter(ABC):
    @abstractmethod
    def join_meeting(self, link: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def leave_meeting(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def send_audio(self, text: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def send_chat(self, text: str) -> None:
        raise NotImplementedError
