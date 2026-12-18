import asyncio
import logging

from .main import bot, dispatcher


async def main() -> None:
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

