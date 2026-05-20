"""Print your Telegram dialogs with their chat IDs. Use the IDs in config.toml.

Run: uv run python list_chats.py
"""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User


def _kind(entity) -> str:
    if isinstance(entity, User):
        return "bot" if entity.bot else "user"
    if isinstance(entity, Channel):
        return "channel" if entity.broadcast else "supergroup"
    if isinstance(entity, Chat):
        return "group"
    return "other"


def _name(entity) -> str:
    if isinstance(entity, User):
        name = " ".join(filter(None, [entity.first_name, entity.last_name]))
        handle = f" @{entity.username}" if entity.username else ""
        return (name or str(entity.id)) + handle
    handle = f" @{entity.username}" if getattr(entity, "username", None) else ""
    return (getattr(entity, "title", None) or str(entity.id)) + handle


async def main() -> None:
    load_dotenv()
    api_id = int(os.environ["TELEGRAM_API_ID"])
    api_hash = os.environ["TELEGRAM_API_HASH"]
    session_path = os.getenv("TELEGRAM_SESSION", "data/telegram")

    if not Path(f"{session_path}.session").exists():
        raise SystemExit(f"session not found at {session_path}.session — run auth.py first")

    client = TelegramClient(session_path, api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        raise SystemExit("session not authorized — run auth.py first")

    print(f"{'ID':>16}  {'KIND':<10}  NAME")
    print("-" * 70)
    async for dialog in client.iter_dialogs():
        print(f"{dialog.id:>16}  {_kind(dialog.entity):<10}  {_name(dialog.entity)}")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
