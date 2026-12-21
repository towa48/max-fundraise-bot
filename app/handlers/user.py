from maxapi.types import ButtonsPayload, CallbackButton, Command, MessageCallback, MessageCreated

from ..database import Fundraiser
from ..services import (
    active_fundraisers,
    get_or_create_chat,
    get_or_create_user,
    set_payment,
    set_user_name,
    user_display_name,
    user_payments,
)
from ..services import mark_payment as mark_payment_service
from ..timezones import to_moscow
from .common import HandlerContext


def register_user_handlers(context: HandlerContext) -> None:
    dispatcher = context.dispatcher

    def payment_view(chat, user):
        items = user_payments(user, chat)
        lines = [
            context.text(
                chat,
                "my_payment",
                number=fund.number,
                title=fund.title,
                amount=context.rubles(fund.amount),
                status=context.text(chat, "paid" if paid else "unpaid"),
            )
            for fund, paid in items
        ]
        buttons = [
            [
                CallbackButton(
                    text=context.text(
                        chat,
                        "payment_unmark_button" if paid else "payment_mark_button",
                        number=fund.number,
                    ),
                    payload=f"payment:{chat.messenger_id}:{fund.number}",
                )
            ]
            for fund, paid in items
        ]
        return (
            "\n".join(lines) if lines else context.text(chat, "fundraisers_empty"),
            [ButtonsPayload(buttons=buttons).pack()] if buttons else [],
        )

    @dispatcher.message_created(Command("сборы"))
    async def list_active(event: MessageCreated) -> None:
        chat = await context.chat(event)
        if context.is_dialog(event):
            await context.reply(event, context.error_text(chat, "dialog_unsupported"))
            return
        people_count = await context.chat_people_count(event)
        parts = []
        buttons = []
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
            buttons.append(
                [
                    CallbackButton(
                        text=context.text(
                            chat,
                            "payment_mark_button",
                            number=fund.number,
                        ),
                        payload=f"fundraiser_payment:{chat.messenger_id}:{fund.number}",
                    )
                ]
            )
        await event.message.answer(
            "\n\n".join(parts) if parts else context.text(chat, "active_empty"),
            attachments=[ButtonsPayload(buttons=buttons).pack()] if buttons else [],
        )

    @dispatcher.message_created(Command("мои"))
    async def my_payments(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        text, attachments = payment_view(chat, user)
        await event.bot.send_message(
            user_id=user_id,
            text=text,
            attachments=attachments,
        )
        await context.reply(event, context.text(chat, "my_payments_sent"))

    @dispatcher.message_callback()
    async def toggle_payment_callback(event: MessageCallback) -> None:
        if event.message is None:
            return
        payload = event.callback.payload or ""
        if not payload.startswith(("payment:", "fundraiser_payment:")):
            return
        payload_parts = payload.split(":")
        if len(payload_parts) != 3:
            return
        try:
            chat_id = int(payload_parts[1])
            fundraiser_number = int(payload_parts[2])
        except ValueError:
            return
        chat_info = await event.bot.get_chat_by_id(chat_id)
        chat = get_or_create_chat(chat_id, chat_info.title or str(chat_id))
        user_id = event.callback.user.user_id
        user = get_or_create_user(
            user_id,
            context.max_user_name(event.callback.user, user_id),
        )
        try:
            fundraiser = Fundraiser.get(
                Fundraiser.chat == chat,
                Fundraiser.number == fundraiser_number,
                Fundraiser.is_active,
            )
            if payload.startswith("fundraiser_payment:"):
                paid, paid_at = mark_payment_service(user, fundraiser)
            else:
                paid = set_payment(user, fundraiser)
        except (Fundraiser.DoesNotExist, ValueError) as error:
            await event.answer(
                notification=context.error_text(
                    chat,
                    "payment_error",
                    error=context.error(chat, error),
                )
            )
            return
        if payload.startswith("fundraiser_payment:"):
            message_key = (
                "payment_marked_for_user"
                if paid
                else "payment_already_marked_for_user"
            )
            notification = context.text(
                chat,
                message_key,
                name=user_display_name(chat, user),
                number=fundraiser.number,
                title=fundraiser.title,
                date=to_moscow(paid_at).strftime(context.text(chat, "date_format")),
            )
            await event.answer(notification=notification)
            await event.bot.send_message(
                chat_id=chat.messenger_id,
                text=notification,
            )
            return
        text, attachments = payment_view(chat, user)
        await event.answer(new_text=text, attachments=attachments)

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
        name = arguments[1].strip() if len(arguments) > 1 else ""
        if not name or name.casefold() in {"/имя", "имя"}:
            await context.reply(
                event,
                context.text(
                    chat,
                    "user_name_current",
                    name=user_display_name(chat, user),
                ),
            )
            return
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
            paid, paid_at = mark_payment_service(user, fundraiser)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "payment_error",
                    error=(
                        context.validate(chat, "argument_required")
                        if isinstance(error, IndexError)
                        else context.error(chat, error)
                    ),
                ),
            )
            return
        await context.reply(
            event,
            context.text(
                chat,
                "payment_marked_for_user" if paid else "payment_already_marked_for_user",
                name=user_display_name(chat, user),
                number=fundraiser.number,
                title=fundraiser.title,
                date=to_moscow(paid_at).strftime(context.text(chat, "date_format")),
            ),
        )
