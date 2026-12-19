from maxapi.types import (
    ButtonsPayload,
    CallbackButton,
    Command,
    MessageCallback,
    MessageCreated,
)

from ..locales import SUPPORTED_LANGUAGES, translate
from ..services import get_or_create_chat, get_or_create_user
from .common import HandlerContext


def register_language_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("язык"))
    async def change_language(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_admin(chat, user):
            await context.reply(event, translate(chat, "admin_only", group="errors"))
            return
        if event.message.body.text.split()[1:]:
            await context.reply(event, translate(chat, "language_usage", group="validate"))
            return
        buttons = [
            CallbackButton(
                text=translate(chat, language, group="language_names"),
                payload=f"language:{language}",
            )
            for language in SUPPORTED_LANGUAGES
        ]
        await event.message.answer(
            translate(chat, "language_select", group="validate"),
            attachments=[ButtonsPayload(buttons=[buttons]).pack()],
        )

    @context.dispatcher.message_callback()
    async def select_language(event: MessageCallback) -> None:
        if event.message is None:
            return
        chat_id = event.message.recipient.chat_id
        chat_info = await event.bot.get_chat_by_id(chat_id)
        chat = get_or_create_chat(chat_id, chat_info.title or str(chat_id))
        payload = event.callback.payload or ""
        if not payload.startswith("language:"):
            return
        user_id = event.callback.user.user_id
        user = get_or_create_user(
            user_id,
            context.max_user_name(event.callback.user, user_id),
        )
        if not context.is_admin(chat, user):
            await event.answer(notification=translate(chat, "admin_only", group="errors"))
            return
        language = payload.removeprefix("language:")
        if language not in SUPPORTED_LANGUAGES:
            await event.answer(
                notification=translate(chat, "language_unsupported", group="validate")
            )
            return
        chat.language = language
        chat.save()
        await event.answer(
            new_text=translate(chat, "language_changed"),
            attachments=[],
        )
