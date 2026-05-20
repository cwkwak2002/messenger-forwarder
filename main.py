import asyncio
import logging
import os

from dotenv import load_dotenv

from messenger_forwarder.adapters.telegram import TelegramAdapter
from messenger_forwarder.core.adapter import MessengerAdapter
from messenger_forwarder.core.config import load as load_config
from messenger_forwarder.core.router import Router


def _build_adapters(platforms: set[str]) -> dict[str, MessengerAdapter]:
    adapters: dict[str, MessengerAdapter] = {}
    if "telegram" in platforms:
        adapters["telegram"] = TelegramAdapter(
            api_id=int(os.environ["TELEGRAM_API_ID"]),
            api_hash=os.environ["TELEGRAM_API_HASH"],
            session_path=os.getenv("TELEGRAM_SESSION", "data/telegram"),
        )
    unknown = platforms - set(adapters)
    if unknown:
        raise RuntimeError(f"unsupported platforms in config: {sorted(unknown)}")
    return adapters


async def main() -> None:
    load_dotenv()
    config = load_config(os.getenv("CONFIG_FILE", "config.toml"))
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    platforms = {r.source_platform for r in config.routes} | {
        r.sink_platform for r in config.routes
    }
    adapters = _build_adapters(platforms)
    router = Router(config.routes, adapters)
    for adapter in adapters.values():
        adapter.on_message(router.handle)

    await asyncio.gather(*(adapter.run() for adapter in adapters.values()))


if __name__ == "__main__":
    asyncio.run(main())
