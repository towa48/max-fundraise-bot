from peewee import ForeignKeyField

from .base import BaseEntity
from .chat import Chat
from .user import User


class ChatTreasurer(BaseEntity):
    chat = ForeignKeyField(Chat, backref="treasurer_assignments", unique=True)
    user = ForeignKeyField(User, backref="treasurer_chats")
