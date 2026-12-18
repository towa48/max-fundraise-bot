from dataclasses import dataclass

from maxapi import Dispatcher
from maxapi.types import MessageCreated

from ..config import Settings
from ..database import Chat, User
from ..locales import error_text, translate
from ..services import get_or_create_chat, is_chat_admin, is_chat_treasurer


@dataclass(frozen=True)
class HandlerContext:
    dispatcher: Dispatcher
    settings: Settings

    @staticmethod
    def sender(event: MessageCreated) -> tuple[int, str]:
        message_sender = event.message.sender
        return int(message_sender.user_id), message_sender.name or str(message_sender.user_id)

    @staticmethod
    def rubles(kopecks: int) -> str:
        return f"{kopecks / 100:.2f} ₽"

    def is_manager(self, chat: Chat, user: User) -> bool:
        return is_chat_treasurer(chat, user) or self.is_admin(chat, user)

    def is_admin(self, chat: Chat, user: User) -> bool:
        return is_chat_admin(chat, user) or user.id in self.settings.administrator_ids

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
    async def chat_people_count(event: MessageCreated) -> int:
        total = 0
        marker = None
        while True:
            page = await event.bot.get_chat_members(
                chat_id=event.chat_id,
                marker=marker,
                count=100,
            )
            total += sum(not member.is_bot for member in page.members)
            if page.marker is None:
                return total
            marker = page.marker

    @staticmethod
    async def chat(event: MessageCreated) -> Chat:
        chat = await event.bot.get_chat_by_id(event.chat_id)
        return get_or_create_chat(event.chat_id, chat.title or str(event.chat_id))
