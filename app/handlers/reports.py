from maxapi.types import ButtonsPayload, CallbackButton, Command, MessageCreated

from ..database import Fundraiser
from ..services import (
    active_fundraisers,
    fundraiser_report,
    get_or_create_user,
    user_display_name,
)
from ..timezones import to_moscow
from .common import HandlerContext


def register_report_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command(["отчет", "отчёт"]))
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
                    amount=context.rubles(item.fundraiser.amount),
                    paid=item.paid_count,
                    people=people_count,
                    total=context.rubles(item.total_kopecks),
                    description=(
                        f" {item.fundraiser.description}" if item.fundraiser.description else ""
                    ),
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
        people_count = await context.chat_people_count(event)
        date_format = context.text(chat, "date_format")
        users = "\n".join(
            f"- {user_display_name(chat, paid_user)} ({to_moscow(paid_at).strftime(date_format)})"
            for paid_user, paid_at in report_data.paid_entries
        )
        await event.message.answer(
            context.text(
                chat,
                "report_one",
                number=fund.number,
                title=fund.title,
                amount=context.rubles(fund.amount),
                paid=report_data.paid_count,
                people=people_count,
                total=context.rubles(report_data.total_kopecks),
                users=users or context.text(chat, "participants_empty"),
            ),
            attachments=[
                ButtonsPayload(
                    buttons=[
                        [
                            CallbackButton(
                                text=context.text(
                                    chat,
                                    "payment_mark_button",
                                    number=fund.number,
                                ),
                                payload=(
                                    f"fundraiser_payment:{chat.messenger_id}:"
                                    f"{fund.number}"
                                ),
                            )
                        ]
                    ]
                ).pack()
            ],
        )
