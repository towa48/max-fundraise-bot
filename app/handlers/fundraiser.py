from decimal import Decimal, InvalidOperation

from maxapi.types import Command, MessageCreated

from ..services import create_fundraiser, get_or_create_user
from .common import HandlerContext


def register_fundraiser_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("создать"))
    async def create_command(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(user):
            await context.reply(event, "Команда доступна только казначею или администратору.")
            return
        try:
            _, raw = event.message.body.text.split(maxsplit=1)
            title, amount, *description = [part.strip() for part in raw.split("|")]
            amount_kopecks = int(
                (Decimal(amount.replace(",", ".")) * 100).quantize(Decimal("1"))
            )
            fundraiser = create_fundraiser(
                user, title, amount_kopecks, description[0] if description else ""
            )
        except (IndexError, InvalidOperation, ValueError):
            await context.reply(event, "Формат: /создать Название | сумма в рублях | описание")
            return
        description = f"\n{fundraiser.description}" if fundraiser.description else ""
        await event.bot.send_message(
            chat_id=event.chat_id,
            text=(
                f"#{fundraiser.id} 📣 Организован новый сбор: {fundraiser.title}\n"
                f"💰 Собираем по {context.rubles(fundraiser.target_kopecks)}{description}"
            ),
        )

