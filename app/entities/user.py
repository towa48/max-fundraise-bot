from datetime import UTC, datetime

from peewee import CharField, DateTimeField, IntegerField

from .base import BaseEntity


class User(BaseEntity):
    id = IntegerField(primary_key=True)
    name = CharField()
    created_at = DateTimeField(default=lambda: datetime.now(UTC))

