from maxapi import Bot

from .config import Settings
from .crypto import configure_encryption
from .database import initialize_database
from .scheduler import create_scheduler

settings = Settings()
if not settings.encryption_key:
    raise ValueError("ENCRYPTION_KEY обязателен для запуска приложения.")
configure_encryption(settings.encryption_key)
initialize_database(settings.database_path)


async def run() -> None:
    if not settings.max_bot_token:
        raise ValueError("MAX_BOT_TOKEN обязателен для запуска шедулера.")
    bot = Bot(settings.max_bot_token)
    scheduler = create_scheduler(bot, settings=settings)
    scheduler.start()
    try:
        if settings.app_env.lower() == "development":
            from .adapters.console import run

            await run(settings)
            return
        from .adapters.max import run

        await run(settings, bot)
    finally:
        scheduler.shutdown(wait=False)
