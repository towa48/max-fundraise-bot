from dataclasses import dataclass
from datetime import UTC, datetime

from .database import Fundraiser, Payment, User


@dataclass(frozen=True)
class FundraiserStats:
    fundraiser: Fundraiser
    paid_count: int
    total_kopecks: int


@dataclass(frozen=True)
class FundraiserReport:
    fundraiser: Fundraiser
    paid_count: int
    total_kopecks: int
    paid_users: list[User]


def get_or_create_user(user_id: int, name: str) -> User:
    user, created = User.get_or_create(id=user_id, defaults={"name": name or str(user_id)})
    if not created and name and user.name != name:
        User.update(name=name).where(User.id == user_id).execute()
        user.name = name
    return user


def create_fundraiser(
    creator: User, title: str, target_kopecks: int, description: str = ""
) -> Fundraiser:
    if not title.strip():
        raise ValueError("Название сбора не может быть пустым.")
    if target_kopecks <= 0:
        raise ValueError("Сумма должна быть больше нуля.")
    return Fundraiser.create(
        title=title.strip(),
        description=description.strip(),
        target_kopecks=target_kopecks,
        creator=creator,
    )


def set_payment(user: User, fundraiser: Fundraiser) -> bool:
    fundraiser = Fundraiser.get_by_id(fundraiser.id)
    if not fundraiser.is_active:
        raise ValueError("Сбор уже закрыт.")
    payment, created = Payment.get_or_create(
        user=user,
        fundraiser=fundraiser,
        defaults={"amount_kopecks": fundraiser.target_kopecks},
    )
    if not created:
        payment.delete_instance()
    return created


def close_fundraiser(fundraiser_id: int) -> Fundraiser:
    fundraiser = Fundraiser.get_by_id(fundraiser_id)
    if not fundraiser.is_active:
        raise ValueError("Сбор уже закрыт.")
    fundraiser.is_active = False
    fundraiser.closed_at = datetime.now(UTC)
    fundraiser.save()
    return fundraiser


def restore_fundraiser(fundraiser_id: int) -> Fundraiser:
    fundraiser = Fundraiser.get_by_id(fundraiser_id)
    if fundraiser.is_active:
        raise ValueError("Сбор уже активен.")
    fundraiser.is_active = True
    fundraiser.closed_at = None
    fundraiser.save()
    return fundraiser


def active_fundraisers() -> list[FundraiserStats]:
    result = []
    for fundraiser in Fundraiser.select().where(Fundraiser.is_active):
        payments = Payment.select().where(Payment.fundraiser == fundraiser)
        result.append(
            FundraiserStats(
                fundraiser,
                payments.count(),
                sum(payment.amount_kopecks for payment in payments),
            )
        )
    return result


def fundraiser_stats() -> list[FundraiserStats]:
    result = []
    for fundraiser in Fundraiser.select().order_by(Fundraiser.created_at.desc()):
        payments = Payment.select().where(Payment.fundraiser == fundraiser)
        result.append(
            FundraiserStats(
                fundraiser,
                payments.count(),
                sum(payment.amount_kopecks for payment in payments),
            )
        )
    return result


def archived_fundraisers() -> list[FundraiserStats]:
    result = []
    for fundraiser in Fundraiser.select().where(~Fundraiser.is_active):
        payments = Payment.select().where(Payment.fundraiser == fundraiser)
        result.append(
            FundraiserStats(
                fundraiser,
                payments.count(),
                sum(payment.amount_kopecks for payment in payments),
            )
        )
    return result


def fundraiser_report(fundraiser_id: int) -> FundraiserReport:
    fundraiser = Fundraiser.get_by_id(fundraiser_id)
    payments = list(
        Payment.select(Payment, User)
        .join(User)
        .where(Payment.fundraiser == fundraiser)
        .order_by(Payment.paid_at)
    )
    return FundraiserReport(
        fundraiser=fundraiser,
        paid_count=len(payments),
        total_kopecks=sum(payment.amount_kopecks for payment in payments),
        paid_users=[payment.user for payment in payments],
    )


def user_payments(user: User) -> list[tuple[Fundraiser, bool]]:
    return [
        (
            fundraiser,
            Payment.select()
            .where(Payment.user == user, Payment.fundraiser == fundraiser)
            .exists(),
        )
        for fundraiser in Fundraiser.select().order_by(Fundraiser.created_at.desc())
    ]
