"""Configuration helpers for the agro intelligence bot."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class BotConfig:
    """Runtime configuration loaded from the environment."""

    telegram_token: str
    data_path: str
    cache_ttl_seconds: int = 1800
    webhook_port: int | None = None

    @classmethod
    def from_env(cls) -> "BotConfig":
        token = os.getenv("TELEGRAM_TOKEN")
        if not token:
            raise RuntimeError(
                "TELEGRAM_TOKEN is not set. Export the bot token obtained from BotFather."
            )

        data_path = os.getenv("DATA_PATH", os.path.join(os.path.dirname(__file__), "data"))
        cache_ttl = int(os.getenv("CACHE_TTL_SECONDS", "1800"))
        webhook_port_env = os.getenv("WEBHOOK_PORT")
        webhook_port = int(webhook_port_env) if webhook_port_env else None

        return cls(
            telegram_token=token,
            data_path=data_path,
            cache_ttl_seconds=cache_ttl,
            webhook_port=webhook_port,
        )


def optional_webhook_url() -> Optional[str]:
    """Webhook URL can be provided via the WEBHOOK_URL environment variable."""

    url = os.getenv("WEBHOOK_URL")
    return url or None
