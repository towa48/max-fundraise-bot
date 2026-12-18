from peewee import CharField, ForeignKeyField

from .base import BaseEntity
from .chat import Chat
from .user import User


class ChatUserName(BaseEntity):
    chat = ForeignKeyField(Chat, backref="user_names")
    user = ForeignKeyField(User, backref="chat_names")
    display_name = CharField()

    class Meta:
        indexes = ((("chat", "user"), True),)
