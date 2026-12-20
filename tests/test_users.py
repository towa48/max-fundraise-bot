import pytest

from app.database import User, database
from app.services import get_or_create_chat, get_or_create_user, set_user_name, user_display_name


def test_user_display_name_is_custom_and_survives_real_name_updates():
    user = User.create(id=1, first_name="Реальное", last_name="Имя")

    chat = get_or_create_chat(100, "Первый чат")
    other_chat = get_or_create_chat(200, "Второй чат")
    set_user_name(chat, user, "Имя в первом отчете")
    set_user_name(other_chat, user, "Имя во втором отчете")

    assert user_display_name(chat, user) == "Имя в первом отчете"
    assert user_display_name(other_chat, user) == "Имя во втором отчете"
    updated = get_or_create_user(1, "Новое реальное имя")
    assert updated.first_name == "Новое реальное имя"
    stored_user_name = database.execute_sql(
        "SELECT first_name FROM user WHERE id = 1"
    ).fetchone()[0]
    stored_display_name = database.execute_sql(
        "SELECT display_name FROM chatusername WHERE user_id = 1 AND chat_id = 1"
    ).fetchone()[0]
    assert stored_user_name.startswith("v1:")
    assert stored_display_name.startswith("v1:")
    assert user_display_name(chat, updated) == "Имя в первом отчете"


def test_user_profile_fields_are_encrypted_and_report_name_uses_surname_first():
    user = get_or_create_user(1, "Иван Иванов", "Иван", "Иванов", "ivan")
    chat = get_or_create_chat(100, "Чат")

    assert user_display_name(chat, user) == "Иванов Иван"
    stored = database.execute_sql(
        "SELECT first_name, last_name, username FROM user WHERE id = 1"
    ).fetchone()
    assert all(value.startswith("v1:") for value in stored)


def test_user_display_name_cannot_be_empty():
    user = User.create(id=1, first_name="Реальное", last_name="Имя")

    chat = get_or_create_chat(100, "Чат")
    with pytest.raises(ValueError, match="user_name_empty"):
        set_user_name(chat, user, "  ")
