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
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(user):
            await context.reply(event, "Команда доступна только казначею или администратору.")
            return
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = close_fundraiser(fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(event, f"Не удалось закрыть сбор: {error or 'укажите ID сбора'}.")
            return
        await context.reply(event, f"🔒 Сбор #{fundraiser.id} закрыт.")

    @context.dispatcher.message_created(Command("архив"))
    async def archive(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if user.id not in context.settings.administrator_ids:
            await context.reply(event, "Команда доступна только администратору.")
            return
        items = archived_fundraisers()
        if not items:
            await context.reply(event, "Архивных сборов пока нет.")
            return
        lines = [
            f"#{item.fundraiser.id} {item.fundraiser.title} — "
            f"{item.paid_count} оплат, 💰 {context.rubles(item.total_kopecks)}"
            for item in items
        ]
        await context.reply(event, "🗄️ Архивные сборы:\n" + "\n".join(lines))

    @context.dispatcher.message_created(Command("восстановить"))
    async def restore(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if user.id not in context.settings.administrator_ids:
            await context.reply(event, "Команда доступна только администратору.")
            return
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = restore_fundraiser(fundraiser_id)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event, f"Не удалось восстановить сбор: {error or 'укажите ID сбора'}."
            )
            return
        await context.reply(
            event,
            f"✅ Сбор #{fundraiser.id} снова активен.",
        )

