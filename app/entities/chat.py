from datetime import UTC, datetime

from peewee import BigIntegerField, CharField, DateTimeField

from .base import BaseEntity


class Chat(BaseEntity):
    messenger_id = BigIntegerField(unique=True)
    title = CharField()
    language = CharField(default="ru")
    created_at = DateTimeField(default=lambda: datetime.now(UTC))

