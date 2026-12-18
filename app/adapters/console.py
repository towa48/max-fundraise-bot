from decimal import Decimal, InvalidOperation

from ..config import Settings
from ..database import Chat, Fundraiser, User
from ..locales import error_text, translate
from ..services import (
    active_fundraisers,
    archived_fundraisers,
    close_fundraiser,
    create_fundraiser,
    fundraiser_report,
    get_or_create_chat,
    get_or_create_user,
    set_payment,
    set_user_name,
    user_display_name,
    user_payments,
)
from ..services import restore_fundraiser as restore_fundraiser_service


def _rubles(kopecks: int) -> str:
    return f"{kopecks / 100:.2f} ₽"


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
            amount=_rubles(item.fundraiser.target_kopecks),
            paid=item.paid_count,
            people=people_count,
            total=_rubles(item.total_kopecks),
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
    if not report.fundraiser.is_active:
        return ""
    people_count = User.select().count()
    users = "\n".join(
        f"- {user_display_name(chat, user)}" for user in report.paid_users
    )
    return translate(
        chat,
        "report_one",
        number=report.fundraiser.number,
        title=report.fundraiser.title,
        paid=report.paid_count,
        people=people_count,
        total=_rubles(report.total_kopecks),
        users=users or translate(chat, "participants_empty"),
    )


def run(settings: Settings) -> None:
    user_id = min(settings.administrator_ids) if settings.administrator_ids else 1
    user = get_or_create_user(user_id, "Console user")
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
                print(translate(chat, "help"))
            elif command == "/имя":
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
                        status=translate(chat, "paid" if paid else "unpaid"),
                    )
                    for fund, paid in user_payments(user, chat)
                ]
                print(
                    "\n".join(items)
                    if items
                    else translate(chat, "fundraisers_empty")
                )
            elif command == "/оплатил":
                paid = set_payment(
                    user,
                    Fundraiser.get(
                        Fundraiser.chat == chat,
                        Fundraiser.number == int(argument),
                    ),
                )
                print(
                    translate(chat, "payment_marked")
                    if paid
                    else translate(chat, "payment_unmarked")
                )
            elif command == "/создать":
                title, amount, *description = [part.strip() for part in argument.split("|")]
                amount_kopecks = int(
                    (Decimal(amount.replace(",", ".")) * 100).quantize(Decimal("1"))
                )
                fund = create_fundraiser(
                    chat, user, title, amount_kopecks, description[0] if description else ""
                )
                print(
                    translate(
                        chat,
                        "new_fundraiser",
                        number=fund.number,
                        title=fund.title,
                        amount=_rubles(fund.target_kopecks),
                        description="",
                    )
                )
            elif command == "/отчет":
                print(
                    _active_report(chat)
                    if not argument
                    else _format_report(chat, int(argument))
                )
            elif command == "/закрыть":
                fund = close_fundraiser(chat, int(argument))
                print(translate(chat, "closed", number=fund.number))
            elif command == "/архив":
                items = archived_fundraisers(chat)
                print(
                    "\n".join(
                        translate(
                            chat,
                            "archive_line",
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
