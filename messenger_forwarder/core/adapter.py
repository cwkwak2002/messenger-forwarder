from abc import ABC, abstractmethod
from typing import Awaitable, Callable

from .message import Message

OnMessageCallback = Callable[[Message], Awaitable[None]]


class MessengerAdapter(ABC):
    platform: str

    @abstractmethod
    async def run(self) -> None:
        """Connect, register handler, block until disconnected."""

    @abstractmethod
    def on_message(self, callback: OnMessageCallback) -> None:
        """Register a coroutine to be called for each incoming message."""

    @abstractmethod
    async def send(self, target_chat: str, message: Message) -> None:
        """Deliver a message to target_chat. Use platform-native ops when possible."""
