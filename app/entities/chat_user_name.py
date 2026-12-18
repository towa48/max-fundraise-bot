from peewee import ForeignKeyField

from ..fields import EncryptedCharField
from .base import BaseEntity
from .chat import Chat
from .user import User


class ChatUserName(BaseEntity):
    chat = ForeignKeyField(Chat, backref="user_names")
    user = ForeignKeyField(User, backref="chat_names")
    display_name = EncryptedCharField()

    class Meta:
        indexes = ((("chat", "user"), True),)
