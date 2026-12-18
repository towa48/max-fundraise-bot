"""Database facade and schema initialization."""

from pathlib import Path

from .entities import Fundraiser, Payment, User, database

__all__ = ["Fundraiser", "Payment", "User", "database", "initialize_database"]


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    database.init(path)
    database.connect(reuse_if_open=True)
    database.create_tables([User, Fundraiser, Payment])
