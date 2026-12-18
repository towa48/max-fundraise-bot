from maxapi.types import Command, MessageCreated

from ..database import Fundraiser
from ..services import (
    active_fundraisers,
    fundraiser_report,
    fundraiser_stats,
    get_or_create_user,
)
from .common import HandlerContext


def register_report_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("список"))
    async def all_fundraisers(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(user):
            await context.reply(event, "Команда доступна только казначею или администратору.")
            return
        items = [
            f"#{item.fundraiser.id} {item.fundraiser.title} — {item.paid_count} оплат, "
            f"💰 {context.rubles(item.total_kopecks)}"
            for item in fundraiser_stats()
        ]
        await context.reply(event, "\n".join(items) if items else "Сборов пока нет.")

    @context.dispatcher.message_created(Command("отчет"))
    async def report(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(user):
            await context.reply(event, "Команда доступна только казначею или администратору.")
            return
        arguments = event.message.body.text.split()
        if len(arguments) == 1:
            items = active_fundraisers()
            if not items:
                await context.reply(event, "Активных сборов пока нет.")
                return
            people_count = await context.chat_people_count(event)
            lines = [
                f"#{item.fundraiser.id} 💰 {item.fundraiser.title}: "
                f"собираем по {context.rubles(item.fundraiser.target_kopecks)}, "
                f"👥 сдали {item.paid_count} из {people_count}, "
                f"собрано {context.rubles(item.total_kopecks)}"
                for item in items
            ]
            await context.reply(event, "📊 Отчет по активным сборам:\n" + "\n".join(lines))
            return
        try:
            fundraiser_id = int(arguments[1])
            report_data = fundraiser_report(fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event, f"Не удалось сформировать отчет: {error or 'укажите ID сбора'}."
            )
            return
        fund = report_data.fundraiser
        if not fund.is_active:
            return
        people_count = await context.chat_people_count(event)
        users = "\n".join(f"- {paid_user.name}" for paid_user in report_data.paid_users)
        await context.reply(
            event,
            f"#{fund.id} 📊 Отчет по сбору «{fund.title}»\n"
            f"👥 Сдали: {report_data.paid_count} из {people_count}\n"
            f"💰 Собрано: {context.rubles(report_data.total_kopecks)}\n"
            f"Участники:\n{users or '- пока никто не отметил оплату'}",
        )

