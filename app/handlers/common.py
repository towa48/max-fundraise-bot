from dataclasses import dataclass

from maxapi import Dispatcher
from maxapi.enums.chat_type import ChatType
from maxapi.filters.middleware import BaseMiddleware, HandlerCallable
from maxapi.types import MessageCreated
from maxapi.types.updates import UpdateUnion

from ..config import Settings
from ..database import Chat, ChatAdmin, User
from ..locales import error_text, translate
from ..services import get_or_create_chat, is_chat_admin, is_chat_treasurer


class SenderIdentity(str):
    def __new__(
        cls,
        display_name: str,
        first_name: str,
        last_name: str | None,
        username: str | None,
    ) -> "SenderIdentity":
        value = super().__new__(cls, display_name)
        value.first_name = first_name
        value.last_name = last_name
        value.username = username
        return value


@dataclass(frozen=True)
class HandlerContext:
    dispatcher: Dispatcher
    settings: Settings

    @staticmethod
    def sender(event: MessageCreated) -> tuple[int, str]:
        message_sender = event.message.sender
        first_name = getattr(message_sender, "first_name", None) or message_sender.name
        last_name = getattr(message_sender, "last_name", None) or None
        username = getattr(message_sender, "username", None) or None
        display_name = " ".join(part for part in (first_name, last_name) if part) or str(
            message_sender.user_id
        )
        return int(message_sender.user_id), SenderIdentity(
            display_name,
            first_name or str(message_sender.user_id),
            last_name,
            username,
        )

    @staticmethod
    def max_user_name(user: object, user_id: int) -> str:
        first_name = getattr(user, "first_name", None)
        last_name = getattr(user, "last_name", None)
        username = getattr(user, "username", None)
        return " ".join(part for part in (first_name, last_name) if part) or username or str(
            user_id
        )

    @staticmethod
    def rubles(kopecks: int) -> str:
        return f"{kopecks / 100:.0f} ₽"

    def is_manager(self, chat: Chat, user: User) -> bool:
        return is_chat_treasurer(chat, user) or self.is_admin(chat, user)

    def is_admin(self, chat: Chat, user: User) -> bool:
        return is_chat_admin(chat, user) or user.id in self.settings.administrator_ids

    @staticmethod
    def has_chat_admin(chat: Chat) -> bool:
        return ChatAdmin.select().where(ChatAdmin.chat == chat).exists()

    @staticmethod
    async def reply(event: MessageCreated, text: str) -> None:
        await event.message.answer(text)

    @staticmethod
    def text(chat: Chat, key: str, **kwargs: object) -> str:
        return translate(chat, key, **kwargs)

    @staticmethod
    def validate(chat: Chat, key: str, **kwargs: object) -> str:
        return translate(chat, key, group="validate", **kwargs)

    @staticmethod
    def error_text(chat: Chat, key: str, **kwargs: object) -> str:
        return translate(chat, key, group="errors", **kwargs)

    @staticmethod
    def error(chat: Chat, error: BaseException) -> str:
        return error_text(chat, error)

    @staticmethod
    def is_dialog(event: MessageCreated) -> bool:
        return event.message.recipient.chat_type == ChatType.DIALOG

    @staticmethod
    async def chat_people_count(event: MessageCreated) -> int:
        chat_id = event.message.recipient.chat_id
        total = 0
        marker = None
        while True:
            page = await event.bot.get_chat_members(
                chat_id=chat_id,
                marker=marker,
                count=100,
            )
            total += sum(not member.is_bot for member in page.members)
            if page.marker is None:
                return total
            marker = page.marker

    @staticmethod
    async def chat(event: MessageCreated) -> Chat:
        chat_id = event.message.recipient.chat_id
        chat = await event.bot.get_chat_by_id(chat_id)
        return get_or_create_chat(chat_id, chat.title or str(chat_id))


class ChatAccessMiddleware(BaseMiddleware):
    def __init__(self, settings: Settings) -> None:
        self.allowed_chats = settings.allowed_chats

    async def __call__(
        self,
        handler: HandlerCallable,
        event_object: UpdateUnion,
        data: dict[str, object],
    ) -> object:
        chat_id, _ = event_object.get_ids()
        if not self.allowed_chats or chat_id in self.allowed_chats:
            return await handler(event_object, data)
        if chat_id is None:
            return None
        message = getattr(event_object, "message", None)
        if message is not None:
            chat = get_or_create_chat(chat_id, str(chat_id))
            await message.answer(translate(chat, "chat_not_allowed", group="errors"))
        return None
