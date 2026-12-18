from maxapi import Bot, Dispatcher

from ..config import Settings
from ..handlers.commands import register_handlers
from ..scheduler import create_scheduler


async def run(settings: Settings) -> None:
    if not settings.max_bot_token:
        raise ValueError("MAX_BOT_TOKEN обязателен для production-режима.")
    bot = Bot(settings.max_bot_token)
    dispatcher = Dispatcher()
    register_handlers(dispatcher, settings)
    scheduler = create_scheduler(bot)
    scheduler.start()
    try:
        await dispatcher.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
