from app.database import Fundraiser, User
from app.services import (
    active_fundraisers,
    close_fundraiser,
    create_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    restore_fundraiser,
    set_payment,
)


def test_active_fundraisers_are_ordered_by_number():
    user = User.create(id=1, first_name="Анна")
    chat = get_or_create_chat(100, "Чат")
    first = create_fundraiser(chat, user, "Первый", 100)
    second = create_fundraiser(chat, user, "Второй", 100)
    Fundraiser.update(number=3).where(Fundraiser.id == first.id).execute()
    Fundraiser.update(number=1).where(Fundraiser.id == second.id).execute()

    assert [item.fundraiser.number for item in active_fundraisers(chat)] == [
        1,
        3,
    ]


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
