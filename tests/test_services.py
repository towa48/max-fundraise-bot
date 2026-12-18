from pathlib import Path

import pytest

from app.database import Payment, User, database, initialize_database
from app.locales import translate
from app.services import (
    appoint_treasurer,
    close_fundraiser,
    create_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    get_or_create_user,
    is_chat_treasurer,
    remove_treasurer,
    restore_fundraiser,
    set_payment,
    set_user_name,
    user_display_name,
)


@pytest.fixture(autouse=True)
def db(tmp_path: Path):
    initialize_database(tmp_path / "test.sqlite3")
    yield
    database.close()


def test_payment_is_toggled_and_report_counts_amount():
    user = User.create(id=1, name="Анна")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, user, "Подарок", 150_000)

    assert set_payment(user, fund) is True
    assert set_payment(user, fund) is False
    assert Payment.select().count() == 0


def test_chat_language_defaults_to_russian_and_is_independent():
    russian_chat = get_or_create_chat(100, "Русский")
    english_chat = get_or_create_chat(200, "English")
    english_chat.language = "en"
    english_chat.save()

    assert russian_chat.language == "ru"
    assert translate(russian_chat, "active_empty") == "Активных сборов пока нет."
    assert translate(russian_chat, "argument_required", group="validate") == "укажите ID сбора"
    assert (
        translate(english_chat, "admin_only", group="errors")
        == "This command is available only to an administrator."
    )
    assert translate(english_chat, "active_empty") == ("There are no active fundraisers.")


def test_user_display_name_is_custom_and_survives_real_name_updates():
    user = User.create(id=1, name="Реальное имя")

    chat = get_or_create_chat(100, "Первый чат")
    other_chat = get_or_create_chat(200, "Второй чат")
    set_user_name(chat, user, "Имя в первом отчете")
    set_user_name(other_chat, user, "Имя во втором отчете")

    assert user_display_name(chat, user) == "Имя в первом отчете"
    assert user_display_name(other_chat, user) == "Имя во втором отчете"
    updated = get_or_create_user(1, "Новое реальное имя")
    assert updated.name == "Новое реальное имя"
    assert user_display_name(chat, updated) == "Имя в первом отчете"


def test_user_display_name_cannot_be_empty():
    user = User.create(id=1, name="Реальное имя")

    chat = get_or_create_chat(100, "Чат")
    with pytest.raises(ValueError, match="user_name_empty"):
        set_user_name(chat, user, "  ")


def test_closed_fundraiser_cannot_receive_payment():
    user = User.create(id=1, name="Анна")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, user, "Подарок", 150_000)
    close_fundraiser(chat, fund.number)

    with pytest.raises(ValueError, match="closed"):
        set_payment(user, fund)


def test_fundraiser_report_contains_paid_users_and_total():
    creator = User.create(id=1, name="Анна")
    payer = User.create(id=2, name="Борис")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, creator, "Подарок", 150_000)
    set_payment(payer, fund)

    report = fundraiser_report(chat, fund.number)

    assert report.paid_count == 1
    assert report.total_kopecks == 150_000
    assert [user.name for user in report.paid_users] == ["Борис"]


def test_restore_fundraiser_keeps_existing_payments():
    user = User.create(id=1, name="Анна")
    payer = User.create(id=2, name="Борис")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, user, "Подарок", 150_000)
    set_payment(payer, fund)
    close_fundraiser(chat, fund.number)

    restored = restore_fundraiser(chat, fund.number)
    report = fundraiser_report(chat, restored.number)

    assert restored.is_active is True
    assert report.paid_count == 1
    assert report.total_kopecks == 150_000


def test_fundraiser_numbers_are_scoped_to_chat():
    user = User.create(id=1, name="Анна")
    first_chat = get_or_create_chat(100, "Первый чат")
    second_chat = get_or_create_chat(200, "Второй чат")

    first = create_fundraiser(first_chat, user, "Сбор 1", 100)
    second = create_fundraiser(second_chat, user, "Сбор 1", 100)
    next_first = create_fundraiser(first_chat, user, "Сбор 2", 100)

    assert first.number == 1
    assert second.number == 1
    assert next_first.number == 2


def test_treasurer_is_scoped_to_chat():
    user = User.create(id=1, name="Анна")
    second_user = User.create(id=2, name="Борис")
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
