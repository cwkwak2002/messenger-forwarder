import logging
from pathlib import Path

from telethon import TelegramClient, events

from ..core.adapter import MessengerAdapter, OnMessageCallback
from ..core.message import Message

logger = logging.getLogger(__name__)


def _coerce_chat(chat: str) -> str | int:
    # Telegram chat IDs are signed integers; usernames stay as strings (e.g. "@channel").
    s = chat.lstrip("-")
    return int(chat) if s.isdigit() else chat


class TelegramAdapter(MessengerAdapter):
    platform = "telegram"

    def __init__(self, api_id: int, api_hash: str, session_path: str | Path) -> None:
        Path(session_path).parent.mkdir(parents=True, exist_ok=True)
        self._client = TelegramClient(str(session_path), api_id, api_hash)
        self._callbacks: list[OnMessageCallback] = []

    def on_message(self, callback: OnMessageCallback) -> None:
        self._callbacks.append(callback)

    async def run(self) -> None:
        await self._client.connect()
        if not await self._client.is_user_authorized():
            raise RuntimeError(
                "Telegram session not authorized. "
                "Run `uv run python auth.py` to log in first."
            )

        @self._client.on(events.NewMessage())
        async def _on_new(event):
            msg = Message(
                platform=self.platform,
                chat_id=str(event.chat_id),
                sender=str(event.sender_id) if event.sender_id else None,
                text=event.message.text or "",
                timestamp=event.message.date,
                raw=event.message,
            )
            for cb in self._callbacks:
                try:
                    await cb(msg)
                except Exception:
                    logger.exception("on_message callback failed")

        me = await self._client.get_me()
        logger.info("telegram connected as %s (@%s)", me.first_name, me.username)
        await self._client.run_until_disconnected()

    async def send(self, target_chat: str, message: Message) -> None:
        target = _coerce_chat(target_chat)
        if message.platform == self.platform and message.raw is not None:
            # Re-send rather than forward, so the "Forwarded from" header is not attached.
            await self._client.send_message(target, message=message.raw)
        else:
            await self._client.send_message(target, message.text)
