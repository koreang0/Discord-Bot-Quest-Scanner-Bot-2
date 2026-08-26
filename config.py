import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Config:
    token: str
    guild_id: int | None
    channel_id: int | None
    scan_interval: int
    source_url: str | None

def optional_int(value):
    return int(value) if value and value.strip() else None

def load_config():
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("DISCORD_TOKEN is missing.")
    return Config(
        token=token,
        guild_id=optional_int(os.getenv("DISCORD_GUILD_ID")),
        channel_id=optional_int(os.getenv("QUEST_CHANNEL_ID")),
        scan_interval=max(60, int(os.getenv("SCAN_INTERVAL_SECONDS", "900"))),
        source_url=os.getenv("QUEST_SOURCE_URL", "").strip() or None,
    )
