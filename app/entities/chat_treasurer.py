from peewee import ForeignKeyField

from .base import BaseEntity
from .chat import Chat
from .user import User


class ChatTreasurer(BaseEntity):
    chat = ForeignKeyField(Chat, backref="treasurer_assignments")
    user = ForeignKeyField(User, backref="treasurer_chats")

    class Meta:
        indexes = ((("chat", "user"), True),)
