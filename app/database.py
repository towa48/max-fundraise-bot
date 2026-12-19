"""Database facade and schema initialization."""

from pathlib import Path

from .crypto import migrate_legacy_values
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


def _migrate_user_columns() -> None:
    if User._meta.table_name not in database.get_tables():
        return
    columns = {column.name for column in database.get_columns(User._meta.table_name)}
    for column in ("first_name", "last_name", "username"):
        if column not in columns:
            database.execute_sql(f"ALTER TABLE user ADD COLUMN {column} VARCHAR(255)")


def _migrate_users_to_name_fields() -> None:
    for user in User.select():
        if user.first_name is not None:
            continue
        user.first_name = user.name
        user.save(only=[User.first_name])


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


def _legacy_fundraiser_columns() -> set[str]:
    return {column.name for column in database.get_columns(Fundraiser._meta.table_name)}


def _add_fundraiser_chat_columns(columns: set[str]) -> None:
    if "chat_id" not in columns:
        database.execute_sql("ALTER TABLE fundraiser ADD COLUMN chat_id INTEGER")
    if "number" not in columns:
        database.execute_sql("ALTER TABLE fundraiser ADD COLUMN number INTEGER")


def _migrate_fundraisers_to_chat() -> None:
    database.create_tables([Chat])
    migrated_chat, _ = Chat.get_or_create(
        messenger_id=0,
        defaults={"title": "Migrated chat"},
    )
    for number, fundraiser in enumerate(Fundraiser.select().order_by(Fundraiser.id), start=1):
        Fundraiser.update(chat=migrated_chat, number=number).where(
            Fundraiser.id == fundraiser.id
        ).execute()


def _migrate() -> None:
    _migrate_chat_language()
    _migrate_chat_treasurer()
    _migrate_user_columns()
    if Fundraiser._meta.table_name not in database.get_tables():
        return
    columns = _legacy_fundraiser_columns()
    if "chat_id" in columns and "number" in columns:
        return
    _add_fundraiser_chat_columns(columns)
    _migrate_fundraisers_to_chat()


def _migrate_chat_language() -> None:
    if Chat._meta.table_name not in database.get_tables():
        return
    columns = {column.name for column in database.get_columns(Chat._meta.table_name)}
    if "language" not in columns:
        database.execute_sql(
            "ALTER TABLE chat ADD COLUMN language VARCHAR(2) NOT NULL DEFAULT 'ru'"
        )


def _migrate_chat_treasurer() -> None:
    if ChatTreasurer._meta.table_name not in database.get_tables():
        return
    indexes = database.execute_sql(
        f"PRAGMA index_list({ChatTreasurer._meta.table_name})"
    ).fetchall()
    has_chat_only_unique_index = any(
        index[2]
        and [
            column[2]
            for column in database.execute_sql(f"PRAGMA index_info({index[1]})").fetchall()
        ]
        == ["chat_id"]
        for index in indexes
    )
    if not has_chat_only_unique_index:
        return
    table = ChatTreasurer._meta.table_name
    old_table = f"{table}_old"
    database.execute_sql(f"ALTER TABLE {table} RENAME TO {old_table}")
    database.create_tables([ChatTreasurer])
    database.execute_sql(
        f"INSERT INTO {table} (id, chat_id, user_id) SELECT id, chat_id, user_id FROM {old_table}"
    )
    database.execute_sql(f"DROP TABLE {old_table}")


def _create_indexes() -> None:
    database.execute_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS fundraiser_chat_number ON fundraiser (chat_id, number)"
    )


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    database.init(path)
    database.connect(reuse_if_open=True)
    _migrate()
    database.create_tables(
        [Chat, User, Fundraiser, ChatAdmin, ChatTreasurer, ChatUserName, Payment]
    )
    migrate_legacy_values(database, User._meta.table_name, "name")
    _migrate_users_to_name_fields()
    migrate_legacy_values(database, ChatUserName._meta.table_name, "display_name")
    _create_indexes()
