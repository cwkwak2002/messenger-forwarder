import logging

from .adapter import MessengerAdapter
from .config import Route
from .message import Message

logger = logging.getLogger(__name__)


class Router:
    def __init__(
        self,
        routes: list[Route],
        adapters: dict[str, MessengerAdapter],
    ) -> None:
        self._adapters = adapters
        self._index: dict[tuple[str, str], list[tuple[str, str]]] = {}
        for r in routes:
            key = (r.source_platform, r.source_chat)
            self._index.setdefault(key, []).append((r.sink_platform, r.sink_chat))

    async def handle(self, message: Message) -> None:
        sinks = self._index.get((message.platform, message.chat_id))
        if not sinks:
            return

        for sink_platform, sink_chat in sinks:
            adapter = self._adapters.get(sink_platform)
            if adapter is None:
                logger.warning("no adapter for sink platform %s", sink_platform)
                continue
            try:
                await adapter.send(sink_chat, message)
            except Exception:
                logger.exception(
                    "forward failed: %s:%s -> %s:%s",
                    message.platform,
                    message.chat_id,
                    sink_platform,
                    sink_chat,
                )
