import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Route:
    source_platform: str
    source_chat: str
    sink_platform: str
    sink_chat: str


@dataclass
class Config:
    routes: list[Route]
    log_level: str = "INFO"


def load(path: str | Path) -> Config:
    with open(path, "rb") as f:
        data = tomllib.load(f)

    routes = [
        Route(
            source_platform=r["source_platform"],
            source_chat=str(r["source_chat"]),
            sink_platform=r["sink_platform"],
            sink_chat=str(r["sink_chat"]),
        )
        for r in data.get("routes", [])
    ]
    return Config(routes=routes, log_level=data.get("log_level", "INFO"))
