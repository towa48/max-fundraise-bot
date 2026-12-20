from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from app.crypto import configure_encryption
from app.database import ChatAdmin, Fundraiser, Payment, User, database, initialize_database
from app.locales import translate, translate_plural
from app.scheduler import (
    MOSCOW_TIMEZONE,
    create_scheduler,
    orthodox_easter,
    variable_holiday_greeting,
)
from app.services import (
    appoint_chat_admin,
    appoint_treasurer,
    close_fundraiser,
    create_fundraiser,
    delete_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    get_or_create_user,
    is_chat_admin,
    is_chat_treasurer,
    remove_treasurer,
    restore_fundraiser,
    set_payment,
    set_user_name,
    user_display_name,
    user_payments,
)


@pytest.fixture(autouse=True)
def db(tmp_path: Path):
    configure_encryption("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
    initialize_database(tmp_path / "test.sqlite3")
    yield
    database.close()


def test_payment_is_toggled_and_report_counts_amount():
    user = User.create(id=1, first_name="Анна")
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


@pytest.mark.parametrize(
    ("count", "expected"),
    ((1, "сдал"), (2, "сдали"), (5, "сдали"), (21, "сдал")),
)
def test_archive_line_uses_russian_plural_rules(count: int, expected: str):
    chat = get_or_create_chat(100, "Чат")

    assert expected in translate_plural(
        chat,
        "archive_line",
        count,
        number=1,
        title="НГ",
        paid=count,
        total="100 ₽",
    )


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
    stored_user_name = database.execute_sql("SELECT first_name FROM user WHERE id = 1").fetchone()[
        0
    ]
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


def test_closed_fundraiser_cannot_receive_payment():
    user = User.create(id=1, first_name="Анна")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, user, "Подарок", 150_000)
    close_fundraiser(chat, fund.number)

    with pytest.raises(ValueError, match="closed"):
        set_payment(user, fund)


def test_user_payments_excludes_closed_fundraisers():
    user = User.create(id=1, first_name="Анна")
    chat = get_or_create_chat(100, "Чат")
    active = create_fundraiser(chat, user, "Активный", 100)
    closed = create_fundraiser(chat, user, "Закрытый", 100)
    close_fundraiser(chat, closed.number)

    payments = user_payments(user, chat)

    assert [fundraiser.number for fundraiser, _ in payments] == [active.number]


def test_user_payments_are_ordered_by_fundraiser_number():
    user = User.create(id=1, first_name="Анна")
    chat = get_or_create_chat(100, "Чат")
    first = create_fundraiser(chat, user, "Первый", 100)
    second = create_fundraiser(chat, user, "Второй", 100)

    payments = user_payments(user, chat)

    assert [fundraiser.number for fundraiser, _ in payments] == [first.number, second.number]


def test_new_year_scheduler_configuration():
    scheduler = create_scheduler(object())
    new_year_job = scheduler.get_job("new-year-greeting")
    womens_day_job = scheduler.get_job("womens-day-greeting")

    assert new_year_job is not None
    assert womens_day_job is not None
    new_year_fields = {field.name: str(field) for field in new_year_job.trigger.fields}
    womens_day_fields = {field.name: str(field) for field in womens_day_job.trigger.fields}
    assert new_year_fields["month"] == "1"
    assert new_year_fields["day"] == "1"
    assert new_year_fields["hour"] == "0"
    assert new_year_fields["minute"] == "0"
    assert womens_day_fields["month"] == "3"
    assert womens_day_fields["day"] == "8"
    assert womens_day_fields["hour"] == "8"
    assert womens_day_fields["minute"] == "0"
    assert str(new_year_job.trigger.timezone) == str(MOSCOW_TIMEZONE)
    assert str(womens_day_job.trigger.timezone) == str(MOSCOW_TIMEZONE)


@pytest.mark.parametrize(
    ("start_date", "greeting"),
    (
        (datetime(2026, 1, 15, 9, 0), "old_new_year"),
        (datetime(2026, 2, 23, 9, 0), "maslenitsa"),
        (datetime(2026, 4, 13, 9, 0), "easter"),
    ),
)
def test_scheduler_moves_passed_variable_holiday_to_next_year(start_date, greeting):
    scheduler = create_scheduler(
        object(),
        start_date.replace(tzinfo=MOSCOW_TIMEZONE),
    )

    matching_jobs = [job for job in scheduler.get_jobs() if job.id.startswith(f"{greeting}-")]
    assert any("-2027-" in job.id for job in matching_jobs)
    assert not any("-2026-" in job.id for job in matching_jobs)


def test_variable_holiday_dates():
    assert orthodox_easter(2026) == date(2026, 4, 12)
    assert variable_holiday_greeting(date(2026, 1, 14)) == "old_new_year"
    assert variable_holiday_greeting(date(2026, 2, 22)) == "maslenitsa"
    assert variable_holiday_greeting(date(2026, 4, 12)) == "easter"


def test_delete_fundraiser_removes_fundraiser_and_payments():
    creator = User.create(id=1, first_name="Анна")
    payer = User.create(id=2, first_name="Борис")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, creator, "Подарок", 150_000)
    set_payment(payer, fund)

    deleted = delete_fundraiser(chat, fund.number)

    assert deleted.id == fund.id
    assert Payment.select().count() == 0
    with pytest.raises(Fundraiser.DoesNotExist):
        fundraiser_report(chat, fund.number)


def test_fundraiser_report_contains_paid_users_and_total():
    creator = User.create(id=1, first_name="Анна")
    payer = User.create(id=2, first_name="Борис")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, creator, "Подарок", 150_000)
    set_payment(payer, fund)

    report = fundraiser_report(chat, fund.number)

    assert report.paid_count == 1
    assert report.total_kopecks == 150_000
    assert [user.first_name for user in report.paid_users] == ["Борис"]


def test_fundraiser_report_contains_payment_dates():
    creator = User.create(id=1, first_name="Анна")
    payer = User.create(id=2, first_name="Борис")
    other_payer = User.create(id=3, first_name="Вера")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, creator, "Подарок", 150_000)
    set_payment(payer, fund)
    set_payment(other_payer, fund)
    first_paid_at = datetime(2026, 12, 18, 7, 30, tzinfo=UTC)
    second_paid_at = datetime(2026, 12, 18, 8, 45, tzinfo=UTC)
    Payment.update(paid_at=second_paid_at).where(Payment.user == payer).execute()
    Payment.update(paid_at=first_paid_at).where(Payment.user == other_payer).execute()

    report = fundraiser_report(chat, fund.number)

    assert report.paid_entries == [
        (other_payer, first_paid_at),
        (payer, second_paid_at),
    ]
    assert first_paid_at.strftime(translate(chat, "date_format")) == "18.12.2026 07:30"


def test_restore_fundraiser_keeps_existing_payments():
    user = User.create(id=1, first_name="Анна")
    payer = User.create(id=2, first_name="Борис")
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
    user = User.create(id=1, first_name="Анна")
    first_chat = get_or_create_chat(100, "Первый чат")
    second_chat = get_or_create_chat(200, "Второй чат")

    first = create_fundraiser(first_chat, user, "Сбор 1", 100)
    second = create_fundraiser(second_chat, user, "Сбор 1", 100)
    next_first = create_fundraiser(first_chat, user, "Сбор 2", 100)

    assert first.number == 1
    assert second.number == 1
    assert next_first.number == 2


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
