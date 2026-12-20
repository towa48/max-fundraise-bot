"""Scheduled messages for chats."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from maxapi import Bot

from .config import Settings
from .database import Chat
from .locales import translate_random
from .s3_backup import run_s3_backup

MOSCOW_TIMEZONE = ZoneInfo("Europe/Moscow")


async def send_greeting_messages(bot: Bot, greeting: str) -> None:
    for chat in Chat.select().where(Chat.messenger_id != 0):
        await bot.send_message(
            chat_id=chat.messenger_id,
            text=translate_random(chat, greeting, group="greetings"),
        )


async def send_new_year_messages(bot: Bot) -> None:
    await send_greeting_messages(bot, "new_year")


async def send_womens_day_messages(bot: Bot) -> None:
    await send_greeting_messages(bot, "womens_day")


def orthodox_easter(year: int) -> date:
    """Return the Gregorian date of Orthodox Easter for a year."""
    a = year % 4
    b = year % 7
    c = year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month = (d + e + 114) // 31
    day = (d + e + 114) % 31 + 1
    return date(year, month, day) + timedelta(days=13)


def variable_holiday_greeting(day: date) -> str | None:
    easter = orthodox_easter(day.year)
    holidays = {
        date(day.year, 1, 14): "old_new_year",
        easter - timedelta(days=49): "maslenitsa",
        easter: "easter",
    }
    return holidays.get(day)


def variable_holiday_date(greeting: str, year: int) -> date:
    if greeting == "old_new_year":
        return date(year, 1, 14)
    easter = orthodox_easter(year)
    return easter - timedelta(days=49) if greeting == "maslenitsa" else easter


def schedule_variable_holiday_jobs(
    scheduler: AsyncIOScheduler,
    bot: Bot,
    now: datetime,
) -> None:
    for greeting in ("old_new_year", "maslenitsa", "easter"):
        scheduled = 0
        year = now.year
        while scheduled < 2:
            holiday_date = variable_holiday_date(greeting, year)
            run_at = datetime.combine(
                holiday_date,
                time(8, 0),
                tzinfo=MOSCOW_TIMEZONE,
            )
            if run_at >= now:
                scheduler.add_job(
                    send_greeting_messages,
                    DateTrigger(run_date=run_at),
                    args=[bot, greeting],
                    id=f"{greeting}-{holiday_date.isoformat()}",
                    replace_existing=True,
                )
                scheduled += 1
            year += 1


def create_scheduler(
    bot: Bot,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> AsyncIOScheduler:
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
    scheduler.add_job(
        send_womens_day_messages,
        CronTrigger(
            month=3,
            day=8,
            hour=8,
            minute=0,
            timezone=MOSCOW_TIMEZONE,
        ),
        args=[bot],
        id="womens-day-greeting",
        replace_existing=True,
    )
    schedule_variable_holiday_jobs(
        scheduler,
        bot,
        now or datetime.now(MOSCOW_TIMEZONE),
    )
    if settings and settings.s3_backup_enabled:
        scheduler.add_job(
            run_s3_backup,
            CronTrigger(
                day_of_week="mon",
                hour=6,
                minute=0,
                timezone=MOSCOW_TIMEZONE,
            ),
            args=[settings],
            id="s3-database-backup",
            replace_existing=True,
        )
    return scheduler
