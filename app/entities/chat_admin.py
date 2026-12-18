from peewee import ForeignKeyField

from .base import BaseEntity
from .chat import Chat
from .user import User


class ChatAdmin(BaseEntity):
    chat = ForeignKeyField(Chat, backref="admin_assignments", unique=True)
    user = ForeignKeyField(User, backref="admin_chats")
