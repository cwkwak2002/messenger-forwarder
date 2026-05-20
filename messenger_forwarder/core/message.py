from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class Message:
    platform: str
    chat_id: str
    sender: str | None
    text: str
    timestamp: datetime
    # Platform-native object kept around so a same-platform sink can re-send
    # the original content (text, media, entities) faithfully.
    # None when the message crossed a platform boundary.
    raw: Any = None
