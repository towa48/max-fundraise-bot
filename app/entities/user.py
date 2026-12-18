from datetime import UTC, datetime

from peewee import BooleanField, CharField, DateTimeField, IntegerField

from .base import BaseEntity


class User(BaseEntity):
    id = IntegerField(primary_key=True)
    name = CharField()
    is_treasurer = BooleanField(default=False)
    created_at = DateTimeField(default=lambda: datetime.now(UTC))

