from maxapi.types import Command, MessageCreated

from ..database import Fundraiser
from ..services import (
    active_fundraisers,
    fundraiser_report,
    fundraiser_stats,
    get_or_create_user,
    user_display_name,
)
from .common import HandlerContext


def register_report_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("список"))
    async def all_fundraisers(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        items = [
            context.text(
                chat,
                "list_line",
                number=item.fundraiser.number,
                title=item.fundraiser.title,
                paid=item.paid_count,
                total=context.rubles(item.total_kopecks),
            )
            for item in fundraiser_stats(chat)
        ]
        await context.reply(
            event,
            "\n".join(items) if items else context.text(chat, "fundraisers_empty"),
        )

    @context.dispatcher.message_created(Command("отчет"))
    async def report(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        arguments = event.message.body.text.split()
        if len(arguments) == 1:
            items = active_fundraisers(chat)
            if not items:
                await context.reply(event, context.text(chat, "active_empty"))
                return
            people_count = await context.chat_people_count(event)
            lines = [
                context.text(
                    chat,
                    "report_line",
                    number=item.fundraiser.number,
                    title=item.fundraiser.title,
                    amount=context.rubles(item.fundraiser.target_kopecks),
                    paid=item.paid_count,
                    people=people_count,
                    total=context.rubles(item.total_kopecks),
                )
                for item in items
            ]
            await context.reply(
                event,
                context.text(
                    chat,
                    "report_all",
                    lines="\n".join(lines),
                ),
            )
            return
        try:
            fundraiser_id = int(arguments[1])
            report_data = fundraiser_report(chat, fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "report_error",
                    error=context.error(chat, error)
                    if error
                    else context.validate(chat, "argument_required"),
                ),
            )
            return
        fund = report_data.fundraiser
        if not fund.is_active:
            return
        people_count = await context.chat_people_count(event)
        users = "\n".join(
            f"- {user_display_name(chat, paid_user)}"
            for paid_user in report_data.paid_users
        )
        await context.reply(
            event,
            context.text(
                chat,
                "report_one",
                number=fund.number,
                title=fund.title,
                paid=report_data.paid_count,
                people=people_count,
                total=context.rubles(report_data.total_kopecks),
                users=users or context.text(chat, "participants_empty"),
            ),
        )

