from datetime import UTC, datetime

from peewee import DateTimeField, ForeignKeyField

from .base import BaseEntity
from .fundraiser import Fundraiser
from .user import User


class Payment(BaseEntity):
    user = ForeignKeyField(User, backref="payments")
    fundraiser = ForeignKeyField(Fundraiser, backref="payments")
    paid_at = DateTimeField(default=lambda: datetime.now(UTC))

    class Meta:
        indexes = ((("user", "fundraiser"), True),)
