"""Entry point for launching the Telegram bot."""
from __future__ import annotations

import logging

from agro_bot.bot import build_bot


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bot = build_bot()
    bot.run()


if __name__ == "__main__":
    main()
