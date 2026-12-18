from pathlib import Path

import pytest

from app.database import Payment, User, database, initialize_database
from app.services import (
    close_fundraiser,
    create_fundraiser,
    fundraiser_report,
    restore_fundraiser,
    set_payment,
)


@pytest.fixture(autouse=True)
def db(tmp_path: Path):
    initialize_database(tmp_path / "test.sqlite3")
    yield
    database.close()


def test_payment_is_toggled_and_report_counts_amount():
    user = User.create(id=1, name="Анна")
    fund = create_fundraiser(user, "Подарок", 150_000)

    assert set_payment(user, fund) is True
    assert set_payment(user, fund) is False
    assert Payment.select().count() == 0


def test_closed_fundraiser_cannot_receive_payment():
    user = User.create(id=1, name="Анна")
    fund = create_fundraiser(user, "Подарок", 150_000)
    close_fundraiser(fund.id)

    with pytest.raises(ValueError, match="закрыт"):
        set_payment(user, fund)


def test_fundraiser_report_contains_paid_users_and_total():
    creator = User.create(id=1, name="Анна")
    payer = User.create(id=2, name="Борис")
    fund = create_fundraiser(creator, "Подарок", 150_000)
    set_payment(payer, fund)

    report = fundraiser_report(fund.id)

    assert report.paid_count == 1
    assert report.total_kopecks == 150_000
    assert [user.name for user in report.paid_users] == ["Борис"]


def test_restore_fundraiser_keeps_existing_payments():
    user = User.create(id=1, name="Анна")
    payer = User.create(id=2, name="Борис")
    fund = create_fundraiser(user, "Подарок", 150_000)
    set_payment(payer, fund)
    close_fundraiser(fund.id)

    restored = restore_fundraiser(fund.id)
    report = fundraiser_report(restored.id)

    assert restored.is_active is True
    assert report.paid_count == 1
    assert report.total_kopecks == 150_000

