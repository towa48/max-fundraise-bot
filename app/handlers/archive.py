from maxapi.types import (
    ButtonsPayload,
    CallbackButton,
    Command,
    MessageCallback,
    MessageCreated,
)

from ..database import Fundraiser
from ..locales import translate_plural
from ..services import (
    archived_fundraisers,
    close_fundraiser,
    delete_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    get_or_create_user,
    restore_fundraiser,
)
from ..timezones import to_moscow
from .common import HandlerContext


def register_archive_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("удалить"))
    async def delete_command(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = Fundraiser.get(Fundraiser.chat == chat, Fundraiser.number == fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "delete_error",
                    error=(
                        context.validate(chat, "argument_required")
                        if isinstance(error, IndexError)
                        else context.error(chat, error)
                    ),
                ),
            )
            return
        payload = f"fundraiser_delete:{fundraiser.number}:{user.id}"
        buttons = [
            [
                CallbackButton(
                    text=context.text(chat, "delete_confirm_button"),
                    payload=f"{payload}:confirm",
                ),
                CallbackButton(
                    text=context.text(chat, "delete_cancel_button"),
                    payload=f"{payload}:cancel",
                ),
            ]
        ]
        await event.message.answer(
            context.text(
                chat,
                "delete_confirm",
                number=fundraiser.number,
                title=fundraiser.title,
                created_at=to_moscow(fundraiser.created_at).strftime("%d.%m.%Y %H:%M"),
            ),
            attachments=[ButtonsPayload(buttons=buttons).pack()],
        )

    @context.dispatcher.message_created(Command("закрыть"))
    async def close_command(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = close_fundraiser(chat, fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "close_error",
                    error=(
                        context.validate(chat, "argument_required")
                        if isinstance(error, IndexError)
                        else context.error(chat, error)
                    ),
                ),
            )
            return
        report = fundraiser_report(chat, fundraiser.number)
        await context.reply(
            event,
            context.text(
                chat,
                "closed",
                number=fundraiser.number,
                title=fundraiser.title,
                total=context.rubles(report.total_kopecks),
            ),
        )

    @context.dispatcher.message_created(Command("архив"))
    async def archive(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        items = archived_fundraisers(chat)
        if not items:
            await context.reply(event, context.text(chat, "archive_empty"))
            return
        lines = [
            translate_plural(
                chat,
                "archive_line",
                item.paid_count,
                number=item.fundraiser.number,
                title=item.fundraiser.title,
                paid=item.paid_count,
                total=context.rubles(item.total_kopecks),
            )
            for item in items
        ]
        await context.reply(event, context.text(chat, "archive", lines="\n".join(lines)))

    @context.dispatcher.message_created(Command("восстановить"))
    async def restore(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = restore_fundraiser(chat, fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "restore_error",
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
            context.text(chat, "restored", number=fundraiser.number),
        )

    @context.dispatcher.message_callback()
    async def confirm_delete(event: MessageCallback) -> None:
        if event.message is None:
            return
        payload = event.callback.payload or ""
        if not payload.startswith("fundraiser_delete:"):
            return
        parts = payload.split(":")
        if len(parts) != 4:
            return
        _, number_text, requester_id_text, action = parts
        if action not in {"confirm", "cancel"}:
            return
        try:
            number = int(number_text)
            requester_id = int(requester_id_text)
        except ValueError:
            return
        chat_id = event.message.recipient.chat_id
        chat_info = await event.bot.get_chat_by_id(chat_id)
        chat = get_or_create_chat(chat_id, chat_info.title or str(chat_id))
        if event.callback.user.user_id != requester_id:
            await event.answer(notification=context.error_text(chat, "delete_not_authorized"))
            return
        user = get_or_create_user(
            event.callback.user.user_id,
            context.max_user_name(event.callback.user, event.callback.user.user_id),
        )
        if not context.is_manager(chat, user):
            await event.answer(notification=context.error_text(chat, "manager_only"))
            return
        if action == "cancel":
            await event.answer(
                new_text=context.text(chat, "delete_cancelled"),
                attachments=[],
            )
            return
        try:
            fundraiser = delete_fundraiser(chat, number)
        except Fundraiser.DoesNotExist:
            await event.answer(notification=context.error_text(chat, "delete_error"))
            return
        await event.answer(
            new_text=context.text(chat, "deleted", number=fundraiser.number),
            attachments=[],
        )
