from maxapi import Bot, Dispatcher

from .config import Settings
from .database import initialize_database
from .handlers.commands import register_handlers

settings = Settings()
initialize_database(settings.database_path)
bot = Bot(settings.max_bot_token)
dispatcher = Dispatcher()
register_handlers(dispatcher, settings)

