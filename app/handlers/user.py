from maxapi.types import Command, MessageCreated

from ..database import Fundraiser
from ..services import (
    active_fundraisers,
    get_or_create_user,
    set_payment,
    set_user_name,
    user_display_name,
    user_payments,
)
from .common import HandlerContext


def register_user_handlers(context: HandlerContext) -> None:
    dispatcher = context.dispatcher

    @dispatcher.message_created(Command("сборы"))
    async def list_active(event: MessageCreated) -> None:
        chat = await context.chat(event)
        people_count = await context.chat_people_count(event)
        parts = []
        for item in active_fundraisers(chat):
            fund = item.fundraiser
            description = f"\n{fund.description}" if fund.description else ""
            parts.append(
                context.text(
                    chat,
                    "fundraiser",
                    number=fund.number,
                    title=fund.title,
                    amount=context.rubles(fund.amount),
                    paid=item.paid_count,
                    people=people_count,
                    total=context.rubles(item.total_kopecks),
                    description=description,
                )
            )
        await context.reply(
            event,
            "\n\n".join(parts) if parts else context.text(chat, "active_empty"),
        )

    @dispatcher.message_created(Command("мои"))
    async def my_payments(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        items = [
            context.text(
                chat,
                "my_payment",
                number=fund.number,
                title=fund.title,
                amount=context.rubles(fund.amount),
                status=context.text(chat, "paid" if paid else "unpaid"),
            )
            for fund, paid in user_payments(user, chat)
        ]
        await context.reply(
            event,
            "\n".join(items) if items else context.text(chat, "fundraisers_empty"),
        )

    @dispatcher.message_created(Command("помощь"))
    async def help_command(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        is_admin = context.is_admin(chat, user)
        is_treasurer = context.is_manager(chat, user) and not is_admin
        show_start = not context.has_chat_admin(chat) or is_admin
        users_help_key = "help_users_with_header" if is_admin or is_treasurer else "help_users"
        help_text = context.text(
            chat,
            users_help_key,
            start=context.text(chat, "start_command") if show_start else "",
        )
        if is_treasurer or is_admin:
            help_text += f"\n\n{context.text(chat, 'help_treasurer')}"
        if is_admin:
            help_text += f"\n\n{context.text(chat, 'help_admin')}"
        await context.reply(event, help_text)

    @dispatcher.message_created(Command("имя"))
    async def set_name(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, sender_name = context.sender(event)
        user = get_or_create_user(user_id, sender_name)
        arguments = event.message.body.text.split(maxsplit=1)
        if len(arguments) == 1:
            await context.reply(
                event,
                context.text(
                    chat,
                    "user_name_current",
                    name=user_display_name(chat, user),
                ),
            )
            return
        name = arguments[1]
        try:
            chat_user_name = set_user_name(chat, user, name)
        except ValueError as error:
            await context.reply(event, context.error_text(chat, error))
            return
        await context.reply(
            event,
            context.text(chat, "user_name_changed", name=chat_user_name.display_name),
        )

    @dispatcher.message_created(Command("оплатил"))
    async def mark_payment(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = Fundraiser.get(Fundraiser.chat == chat, Fundraiser.number == fundraiser_id)
            paid = set_payment(user, fundraiser)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "payment_error",
                    error=context.error(chat, error)
                    if error
                    else context.validate(chat, "argument_required"),
                ),
            )
            return
        await context.reply(
            event,
            context.text(chat, "payment_marked", title=fundraiser.title)
            if paid
            else context.text(chat, "payment_unmarked"),
        )
