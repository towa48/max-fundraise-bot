from datetime import UTC, datetime

import pytest

from app.database import Fundraiser, Payment, User
from app.locales import translate
from app.services import (
    close_fundraiser,
    create_fundraiser,
    delete_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    mark_payment,
    set_payment,
    user_payments,
)
from app.timezones import to_moscow


def test_payment_is_toggled_and_report_counts_amount():
    user = User.create(id=1, first_name="Анна")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, user, "Подарок", 150_000)

    assert set_payment(user, fund) is True
    assert set_payment(user, fund) is False
    assert Payment.select().count() == 0


def test_mark_payment_keeps_existing_payment_and_date():
    user = User.create(id=1, first_name="Анна")
    chat = get_or_create_chat(100, "Чат")
    fund = create_fundraiser(chat, user, "Подарок", 150_000)

    created, paid_at = mark_payment(user, fund)
    original_paid_at = datetime(2026, 12, 18, 7, 30, tzinfo=UTC)
    Payment.update(paid_at=original_paid_at).where(Payment.user == user).execute()

    repeated, repeated_paid_at = mark_payment(user, fund)

    assert created is True
    assert repeated is False
    assert paid_at != repeated_paid_at
    assert repeated_paid_at == original_paid_at
    assert Payment.select().count() == 1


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
    assert to_moscow(first_paid_at).strftime(translate(chat, "date_format")) == "18.12.2026 10:30"
