from app.database import ChatAdmin, User
from app.services import (
    appoint_chat_admin,
    appoint_treasurer,
    get_or_create_chat,
    is_chat_admin,
    is_chat_treasurer,
    remove_treasurer,
)


def test_treasurer_is_scoped_to_chat():
    user = User.create(id=1, first_name="Анна")
    second_user = User.create(id=2, first_name="Борис")
    first_chat = get_or_create_chat(100, "Первый чат")
    second_chat = get_or_create_chat(200, "Второй чат")

    appoint_treasurer(first_chat, user)
    appoint_treasurer(first_chat, second_user)

    assert is_chat_treasurer(first_chat, user) is True
    assert is_chat_treasurer(first_chat, second_user) is True
    assert is_chat_treasurer(second_chat, user) is False

    assert remove_treasurer(first_chat, user) is True
    assert is_chat_treasurer(first_chat, user) is False
    assert is_chat_treasurer(first_chat, second_user) is True
    assert remove_treasurer(first_chat) is True
    assert remove_treasurer(first_chat) is False


def test_chat_admin_is_assigned_once_per_chat():
    first_user = User.create(id=1, first_name="Анна")
    second_user = User.create(id=2, first_name="Борис")
    first_chat = get_or_create_chat(100, "Первый чат")
    second_chat = get_or_create_chat(200, "Второй чат")

    _, created = appoint_chat_admin(first_chat, first_user)
    _, created_again = appoint_chat_admin(first_chat, second_user)
    appoint_chat_admin(second_chat, second_user)

    assert created is True
    assert created_again is False
    assert is_chat_admin(first_chat, first_user) is True
    assert is_chat_admin(first_chat, second_user) is False
    assert is_chat_admin(second_chat, second_user) is True
    assert ChatAdmin.select().count() == 2
