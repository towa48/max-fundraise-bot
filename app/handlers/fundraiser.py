from decimal import Decimal, InvalidOperation

from maxapi.types import ButtonsPayload, CallbackButton, Command, MessageCreated

from ..services import create_fundraiser, get_or_create_user
from .common import HandlerContext


def register_fundraiser_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("создать"))
    async def create_command(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_manager(chat, user):
            await context.reply(event, context.error_text(chat, "manager_only"))
            return
        try:
            _, raw = event.message.body.text.split(maxsplit=1)
            title, amount, *description = [part.strip() for part in raw.split("|")]
            amount_kopecks = int((Decimal(amount.replace(",", ".")) * 100).quantize(Decimal("1")))
            fundraiser = create_fundraiser(
                chat, user, title, amount_kopecks, description[0] if description else ""
            )
        except (IndexError, InvalidOperation, ValueError):
            await context.reply(event, context.validate(chat, "create_format"))
            return
        description = f"\n{fundraiser.description}" if fundraiser.description else ""
        await event.bot.send_message(
            chat_id=event.message.recipient.chat_id,
            text=context.text(
                chat,
                "new_fundraiser",
                number=fundraiser.number,
                title=fundraiser.title,
                amount=context.rubles(fundraiser.amount),
                description=description,
            ),
            attachments=[
                ButtonsPayload(
                    buttons=[
                        [
                            CallbackButton(
                                text=context.text(
                                    chat,
                                    "payment_mark_button",
                                    number=fundraiser.number,
                                ),
                                payload=(
                                    f"fundraiser_payment:{chat.messenger_id}:"
                                    f"{fundraiser.number}"
                                ),
                            )
                        ]
                    ]
                ).pack()
            ],
        )
