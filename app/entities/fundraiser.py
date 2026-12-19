from datetime import UTC, datetime

from peewee import BooleanField, CharField, DateTimeField, ForeignKeyField, IntegerField

from ..fields import EncryptedCharField
from .base import BaseEntity
from .chat import Chat
from .user import User


class Fundraiser(BaseEntity):
    number = IntegerField()
    title = CharField()
    description = EncryptedCharField(default="")
    amount = IntegerField()
    chat = ForeignKeyField(Chat, backref="fundraisers")
    creator = ForeignKeyField(User, backref="created_fundraisers")
    is_active = BooleanField(default=True)
    created_at = DateTimeField(default=lambda: datetime.now(UTC))
    closed_at = DateTimeField(null=True)

    class Meta:
        indexes = ((("chat", "number"), True),)
