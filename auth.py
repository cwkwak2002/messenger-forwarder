"""First-time interactive Telegram login. Creates the .session file.

Run once locally:  uv run python auth.py
Then copy data/telegram.session to the deployment target.
"""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient


async def main() -> None:
    load_dotenv()
    api_id = int(os.environ["TELEGRAM_API_ID"])
    api_hash = os.environ["TELEGRAM_API_HASH"]
    session_path = os.getenv("TELEGRAM_SESSION", "data/telegram")

    Path(session_path).parent.mkdir(parents=True, exist_ok=True)
    client = TelegramClient(session_path, api_id, api_hash)
    await client.start()
    me = await client.get_me()
    print(f"logged in as {me.first_name} (@{me.username}); session → {session_path}.session")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
