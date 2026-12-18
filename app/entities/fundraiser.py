from datetime import UTC, datetime

from peewee import BooleanField, CharField, DateTimeField, ForeignKeyField, IntegerField

from .base import BaseEntity
from .user import User


class Fundraiser(BaseEntity):
    title = CharField()
    description = CharField(default="")
    target_kopecks = IntegerField()
    creator = ForeignKeyField(User, backref="created_fundraisers")
    is_active = BooleanField(default=True)
    created_at = DateTimeField(default=lambda: datetime.now(UTC))
    closed_at = DateTimeField(null=True)
