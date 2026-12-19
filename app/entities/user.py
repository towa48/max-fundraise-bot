from datetime import UTC, datetime

from peewee import DateTimeField, IntegerField

from ..fields import EncryptedCharField
from .base import BaseEntity


class User(BaseEntity):
    id = IntegerField(primary_key=True)
    first_name = EncryptedCharField()
    last_name = EncryptedCharField(null=True)
    username = EncryptedCharField(null=True)
    created_at = DateTimeField(default=lambda: datetime.now(UTC))
