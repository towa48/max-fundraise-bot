from maxapi import Bot, Dispatcher

from ..config import Settings
from ..handlers.commands import register_handlers


async def run(settings: Settings) -> None:
    if not settings.max_bot_token:
        raise ValueError("MAX_BOT_TOKEN обязателен для production-режима.")
    bot = Bot(settings.max_bot_token)
    dispatcher = Dispatcher()
    register_handlers(dispatcher, settings)
    await dispatcher.start_polling(bot)

