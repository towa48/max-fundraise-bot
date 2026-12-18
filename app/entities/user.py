from datetime import UTC, datetime

from peewee import DateTimeField, IntegerField

from ..fields import EncryptedCharField
from .base import BaseEntity


class User(BaseEntity):
    id = IntegerField(primary_key=True)
    name = EncryptedCharField()
    created_at = DateTimeField(default=lambda: datetime.now(UTC))
