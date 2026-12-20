import asyncio
from decimal import Decimal, InvalidOperation

from ..config import Settings
from ..database import Chat, Fundraiser, User
from ..locales import error_text, translate, translate_plural
from ..services import (
    active_fundraisers,
    appoint_chat_admin,
    archived_fundraisers,
    close_fundraiser,
    create_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    get_or_create_user,
    mark_payment,
    set_user_name,
    user_display_name,
    user_payments,
)
from ..services import restore_fundraiser as restore_fundraiser_service
from ..timezones import to_moscow

CONSOLE_USER_ID = 123456789012
CONSOLE_FIRST_NAME = "Иван"
CONSOLE_LAST_NAME = "Иванов"


def _rubles(kopecks: int) -> str:
    return f"{kopecks / 100:.0f} ₽"


def _active_report(chat: Chat) -> str:
    items = active_fundraisers(chat)
    if not items:
        return translate(chat, "active_empty")
    people_count = User.select().count()
    lines = [
        translate(
            chat,
            "report_line",
            number=item.fundraiser.number,
            title=item.fundraiser.title,
            amount=_rubles(item.fundraiser.amount),
            paid=item.paid_count,
            people=people_count,
            total=_rubles(item.total_kopecks),
            description=f" {item.fundraiser.description}" if item.fundraiser.description else "",
        )
        for item in items
    ]
    return translate(
        chat,
        "report_all",
        lines="\n".join(lines),
    )


def _format_report(chat: Chat, fundraiser_id: int) -> str:
    report = fundraiser_report(chat, fundraiser_id)
    people_count = User.select().count()
    users = "\n".join(
        f"- {user_display_name(chat, user)} ("
        f"{to_moscow(paid_at).strftime(translate(chat, 'date_format'))})"
        for user, paid_at in report.paid_entries
    )
    return translate(
        chat,
        "report_one",
        number=report.fundraiser.number,
        title=report.fundraiser.title,
        amount=_rubles(report.fundraiser.amount),
        paid=report.paid_count,
        people=people_count,
        total=_rubles(report.total_kopecks),
        users=users or translate(chat, "participants_empty"),
    )


async def run(settings: Settings) -> None:
    await asyncio.to_thread(_run, settings)


def _run(settings: Settings) -> None:
    user = get_or_create_user(
        CONSOLE_USER_ID,
        f"{CONSOLE_FIRST_NAME} {CONSOLE_LAST_NAME}",
        CONSOLE_FIRST_NAME,
        CONSOLE_LAST_NAME,
    )
    chat = get_or_create_chat(0, "Console chat")
    print(translate(chat, "console_started"))
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text == "/выход":
            return
        if not text:
            continue
        try:
            command, *arguments = text.split(maxsplit=1)
            argument = arguments[0] if arguments else ""
            if command == "/помощь":
                print(
                    "\n\n".join(
                        (
                            translate(
                                chat,
                                "help_users_with_header",
                                start=translate(chat, "start_command"),
                            ),
                            translate(chat, "help_treasurer"),
                            translate(chat, "help_admin"),
                        )
                    )
                )
            elif command == "/старт":
                _, created = appoint_chat_admin(chat, user)
                print(
                    translate(chat, "admin_assigned")
                    if created
                    else translate(chat, "admin_already_assigned", group="errors")
                )
            elif command == "/имя":
                if not argument:
                    print(
                        translate(
                            chat,
                            "user_name_current",
                            name=user_display_name(chat, user),
                        )
                    )
                    continue
                chat_user_name = set_user_name(chat, user, argument)
                print(
                    translate(
                        chat,
                        "user_name_changed",
                        name=chat_user_name.display_name,
                    )
                )
            elif command == "/сборы":
                print(_active_report(chat))
            elif command == "/мои":
                items = [
                    translate(
                        chat,
                        "my_payment",
                        number=fund.number,
                        title=fund.title,
                        amount=_rubles(fund.amount),
                        status=translate(chat, "paid" if paid else "unpaid"),
                    )
                    for fund, paid in user_payments(user, chat)
                ]
                print("\n".join(items) if items else translate(chat, "fundraisers_empty"))
            elif command == "/оплатил":
                fundraiser = Fundraiser.get(
                    Fundraiser.chat == chat,
                    Fundraiser.number == int(argument),
                )
                paid, paid_at = mark_payment(user, fundraiser)
                print(
                    translate(
                        chat,
                        "payment_marked_for_user"
                        if paid
                        else "payment_already_marked_for_user",
                        name=user_display_name(chat, user),
                        number=fundraiser.number,
                        title=fundraiser.title,
                        date=to_moscow(paid_at).strftime(translate(chat, "date_format")),
                    )
                )
            elif command == "/создать":
                title, amount, *description = [part.strip() for part in argument.split("|")]
                amount_kopecks = int(
                    (Decimal(amount.replace(",", ".")) * 100).quantize(Decimal("1"))
                )
                fund = create_fundraiser(
                    chat, user, title, amount_kopecks, description[0] if description else ""
                )
                description_text = f"\n{fund.description}" if fund.description else ""
                print(
                    translate(
                        chat,
                        "new_fundraiser",
                        number=fund.number,
                        title=fund.title,
                        amount=_rubles(fund.amount),
                        description=description_text,
                    )
                )
            elif command == "/отчет":
                print(_active_report(chat) if not argument else _format_report(chat, int(argument)))
            elif command == "/закрыть":
                fund = close_fundraiser(chat, int(argument))
                report = fundraiser_report(chat, fund.number)
                print(
                    translate(
                        chat,
                        "closed",
                        number=fund.number,
                        title=fund.title,
                        total=_rubles(report.total_kopecks),
                    )
                )
            elif command == "/архив":
                items = archived_fundraisers(chat)
                print(
                    "\n".join(
                        translate_plural(
                            chat,
                            "archive_line",
                            item.paid_count,
                            number=item.fundraiser.number,
                            title=item.fundraiser.title,
                            paid=item.paid_count,
                            total=_rubles(item.total_kopecks),
                        )
                        for item in items
                    )
                    or translate(chat, "archive_empty")
                )
            elif command == "/восстановить":
                fund = restore_fundraiser_service(chat, int(argument))
                print(translate(chat, "restored", number=fund.number))
            elif command == "/язык":
                if user.id not in settings.administrator_ids:
                    print(translate(chat, "admin_only", group="errors"))
                elif argument not in ("ru", "en"):
                    print(translate(chat, "language_usage", group="validate"))
                else:
                    chat.language = argument
                    chat.save()
                    print(translate(chat, "language_changed"))
            else:
                print(translate(chat, "unknown_command"))
        except (IndexError, InvalidOperation, ValueError, Fundraiser.DoesNotExist) as error:
            print(
                error_text(chat, error)
                if str(error)
                else translate(
                    chat,
                    "generic_error",
                    group="errors",
                    error="проверьте формат команды",
                )
            )
