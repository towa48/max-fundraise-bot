from dataclasses import dataclass
from datetime import UTC, datetime

from .database import (
    Chat,
    ChatAdmin,
    ChatTreasurer,
    ChatUserName,
    Fundraiser,
    Payment,
    User,
)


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
    paid_entries: list[tuple[User, datetime]]


def get_or_create_user(
    user_id: int,
    name: str,
    first_name: str | None = None,
    last_name: str | None = None,
    username: str | None = None,
) -> User:
    has_identity = hasattr(name, "username")
    identity_first_name = getattr(name, "first_name", None)
    identity_last_name = getattr(name, "last_name", None)
    identity_username = getattr(name, "username", None)
    if first_name is None:
        first_name = identity_first_name or name
    if last_name is None:
        last_name = identity_last_name
    if username is None and has_identity:
        username = identity_username
    first_name = first_name if first_name is not None else name
    last_name = last_name or None
    first_name = first_name or str(user_id)
    user, created = User.get_or_create(
        id=user_id,
        defaults={
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
        },
    )
    updates = {}
    for field, value in (
        ("first_name", first_name),
        ("last_name", last_name),
        ("username", username),
    ):
        if (value is not None or field == "username" and has_identity) and getattr(
            user, field
        ) != value:
            updates[field] = value
            setattr(user, field, value)
    if updates:
        User.update(updates).where(User.id == user_id).execute()
    return user


def get_or_create_chat(messenger_id: int, title: str) -> Chat:
    chat, created = Chat.get_or_create(
        messenger_id=messenger_id,
        defaults={"title": title or str(messenger_id)},
    )
    if not created and title and chat.title != title:
        Chat.update(title=title).where(Chat.id == chat.id).execute()
        chat.title = title
    return chat


def set_user_name(chat: Chat, user: User, name: str) -> ChatUserName:
    name = name.strip()
    if not name:
        raise ValueError("user_name_empty")
    chat_user_name, _ = ChatUserName.get_or_create(
        chat=chat,
        user=user,
        defaults={"display_name": name},
    )
    if chat_user_name.display_name != name:
        chat_user_name.display_name = name
        chat_user_name.save(only=[ChatUserName.display_name])
    return chat_user_name


def user_display_name(chat: Chat, user: User) -> str:
    chat_user_name = ChatUserName.get_or_none(
        ChatUserName.chat == chat,
        ChatUserName.user == user,
    )
    if chat_user_name:
        return chat_user_name.display_name
    return " ".join(part for part in (user.last_name, user.first_name) if part) or str(user.id)


def is_chat_admin(chat: Chat, user: User) -> bool:
    return ChatAdmin.select().where(ChatAdmin.chat == chat, ChatAdmin.user == user).exists()


def appoint_chat_admin(chat: Chat, user: User) -> tuple[ChatAdmin, bool]:
    return ChatAdmin.get_or_create(chat=chat, defaults={"user": user})


def is_chat_treasurer(chat: Chat, user: User) -> bool:
    return (
        ChatTreasurer.select()
        .where(ChatTreasurer.chat == chat, ChatTreasurer.user == user)
        .exists()
    )


def appoint_treasurer(chat: Chat, user: User) -> ChatTreasurer:
    treasurer, _ = ChatTreasurer.get_or_create(chat=chat, user=user)
    return treasurer


def remove_treasurer(chat: Chat, user: User | None = None) -> bool:
    query = ChatTreasurer.delete().where(ChatTreasurer.chat == chat)
    if user is not None:
        query = query.where(ChatTreasurer.user == user)
    return query.execute() > 0


def chat_treasurers(chat: Chat) -> list[User]:
    return [
        assignment.user
        for assignment in ChatTreasurer.select().where(ChatTreasurer.chat == chat).join(User)
    ]


def create_fundraiser(
    chat: Chat, creator: User, title: str, amount_kopecks: int, description: str = ""
) -> Fundraiser:
    if not title.strip():
        raise ValueError("title_empty")
    if amount_kopecks <= 0:
        raise ValueError("amount_invalid")
    with Fundraiser._meta.database.atomic():
        last_number = (
            Fundraiser.select(Fundraiser.number)
            .where(Fundraiser.chat == chat)
            .order_by(Fundraiser.number.desc())
            .first()
        )
        number = last_number.number + 1 if last_number else 1
        return Fundraiser.create(
            number=number,
            title=title.strip(),
            description=description.strip(),
            amount=amount_kopecks,
            chat=chat,
            creator=creator,
        )


def get_fundraiser(chat: Chat, number: int) -> Fundraiser:
    return Fundraiser.get(Fundraiser.chat == chat, Fundraiser.number == number)


def set_payment(user: User, fundraiser: Fundraiser) -> bool:
    fundraiser = Fundraiser.get_by_id(fundraiser.id)
    if not fundraiser.is_active:
        raise ValueError("closed")
    payment, created = Payment.get_or_create(
        user=user,
        fundraiser=fundraiser,
    )
    if not created:
        payment.delete_instance()
    return created


def mark_payment(user: User, fundraiser: Fundraiser) -> tuple[bool, datetime]:
    fundraiser = Fundraiser.get_by_id(fundraiser.id)
    if not fundraiser.is_active:
        raise ValueError("closed")
    payment, created = Payment.get_or_create(
        user=user,
        fundraiser=fundraiser,
    )
    return created, payment.paid_at


def close_fundraiser(chat: Chat, number: int) -> Fundraiser:
    fundraiser = get_fundraiser(chat, number)
    if not fundraiser.is_active:
        raise ValueError("closed")
    fundraiser.is_active = False
    fundraiser.closed_at = datetime.now(UTC)
    fundraiser.save()
    return fundraiser


def restore_fundraiser(chat: Chat, number: int) -> Fundraiser:
    fundraiser = get_fundraiser(chat, number)
    if fundraiser.is_active:
        raise ValueError("active")
    fundraiser.is_active = True
    fundraiser.closed_at = None
    fundraiser.save()
    return fundraiser


def delete_fundraiser(chat: Chat, number: int) -> Fundraiser:
    fundraiser = get_fundraiser(chat, number)
    Payment.delete().where(Payment.fundraiser == fundraiser).execute()
    fundraiser.delete_instance()
    return fundraiser


def active_fundraisers(chat: Chat) -> list[FundraiserStats]:
    result = []
    for fundraiser in (
        Fundraiser.select()
        .where(Fundraiser.chat == chat, Fundraiser.is_active)
        .order_by(Fundraiser.number)
    ):
        payments = Payment.select().where(Payment.fundraiser == fundraiser)
        result.append(
            FundraiserStats(
                fundraiser,
                payments.count(),
                payments.count() * fundraiser.amount,
            )
        )
    return result


def fundraiser_stats(chat: Chat) -> list[FundraiserStats]:
    result = []
    for fundraiser in (
        Fundraiser.select().where(Fundraiser.chat == chat).order_by(Fundraiser.created_at.desc())
    ):
        payments = Payment.select().where(Payment.fundraiser == fundraiser)
        result.append(
            FundraiserStats(
                fundraiser,
                payments.count(),
                payments.count() * fundraiser.amount,
            )
        )
    return result


def archived_fundraisers(chat: Chat) -> list[FundraiserStats]:
    result = []
    for fundraiser in Fundraiser.select().where(Fundraiser.chat == chat, ~Fundraiser.is_active):
        payments = Payment.select().where(Payment.fundraiser == fundraiser)
        result.append(
            FundraiserStats(
                fundraiser,
                payments.count(),
                payments.count() * fundraiser.amount,
            )
        )
    return result


def fundraiser_report(chat: Chat, number: int) -> FundraiserReport:
    fundraiser = get_fundraiser(chat, number)
    payments = list(
        Payment.select(Payment, User)
        .join(User)
        .where(Payment.fundraiser == fundraiser)
        .order_by(Payment.paid_at, Payment.id)
    )
    return FundraiserReport(
        fundraiser=fundraiser,
        paid_count=len(payments),
        total_kopecks=len(payments) * fundraiser.amount,
        paid_users=[payment.user for payment in payments],
        paid_entries=[(payment.user, payment.paid_at) for payment in payments],
    )


def user_payments(user: User, chat: Chat) -> list[tuple[Fundraiser, bool]]:
    return [
        (
            fundraiser,
            Payment.select().where(Payment.user == user, Payment.fundraiser == fundraiser).exists(),
        )
        for fundraiser in Fundraiser.select()
        .where(Fundraiser.chat == chat, Fundraiser.is_active)
        .order_by(Fundraiser.number)
    ]
