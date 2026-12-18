from dataclasses import dataclass

from maxapi import Dispatcher
from maxapi.types import MessageCreated

from ..config import Settings
from ..database import User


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

    def is_manager(self, user: User) -> bool:
        return user.is_treasurer or user.id in self.settings.administrator_ids

    @staticmethod
    async def reply(event: MessageCreated, text: str) -> None:
        await event.message.answer(text)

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

