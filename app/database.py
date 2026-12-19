"""Database facade and schema initialization."""

from pathlib import Path

from .entities import (
    Chat,
    ChatAdmin,
    ChatTreasurer,
    ChatUserName,
    Fundraiser,
    Payment,
    User,
    database,
)

__all__ = [
    "Chat",
    "ChatAdmin",
    "ChatTreasurer",
    "ChatUserName",
    "Fundraiser",
    "Payment",
    "User",
    "database",
    "initialize_database",
]


def _create_indexes() -> None:
    database.execute_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS fundraiser_chat_number ON fundraiser (chat_id, number)"
    )


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    database.init(path)
    database.connect(reuse_if_open=True)
    database.create_tables(
        [Chat, User, Fundraiser, ChatAdmin, ChatTreasurer, ChatUserName, Payment]
    )
    _create_indexes()
