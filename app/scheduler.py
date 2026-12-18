"""Scheduled messages for chats."""

from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from maxapi import Bot

from .database import Chat
from .locales import translate

MOSCOW_TIMEZONE = ZoneInfo("Europe/Moscow")


async def send_new_year_messages(bot: Bot) -> None:
    for chat in Chat.select().where(Chat.messenger_id != 0):
        await bot.send_message(
            chat_id=chat.messenger_id,
            text=translate(chat, "new_year"),
        )


def create_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=MOSCOW_TIMEZONE)
    scheduler.add_job(
        send_new_year_messages,
        CronTrigger(
            month=1,
            day=1,
            hour=0,
            minute=0,
            timezone=MOSCOW_TIMEZONE,
        ),
        args=[bot],
        id="new-year-greeting",
        replace_existing=True,
    )
    return scheduler
