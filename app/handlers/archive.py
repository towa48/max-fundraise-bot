from maxapi.types import Command, MessageCreated

from ..database import Fundraiser
from ..services import (
    archived_fundraisers,
    close_fundraiser,
    get_or_create_user,
    restore_fundraiser,
)
from .common import HandlerContext


def register_archive_handlers(context: HandlerContext) -> None:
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
                    error=context.error(chat, error)
                    if error
                    else context.validate(chat, "argument_required"),
                ),
            )
            return
        await context.reply(
            event, context.text(chat, "closed", number=fundraiser.number)
        )

    @context.dispatcher.message_created(Command("архив"))
    async def archive(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if user.id not in context.settings.administrator_ids:
            await context.reply(event, context.error_text(chat, "admin_only"))
            return
        items = archived_fundraisers(chat)
        if not items:
            await context.reply(event, context.text(chat, "archive_empty"))
            return
        lines = [
            context.text(
                chat,
                "archive_line",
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
        if user.id not in context.settings.administrator_ids:
            await context.reply(event, context.error_text(chat, "admin_only"))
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
                    error=context.error(chat, error)
                    if error
                    else context.validate(chat, "argument_required"),
                ),
            )
            return
        await context.reply(
            event,
            context.text(chat, "restored", number=fundraiser.number),
        )

