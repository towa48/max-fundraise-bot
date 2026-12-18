from maxapi.types import Command, MessageCreated

from ..database import Fundraiser
from ..services import active_fundraisers, get_or_create_user, set_payment, user_payments
from .common import HandlerContext


def register_user_handlers(context: HandlerContext) -> None:
    dispatcher = context.dispatcher

    @dispatcher.message_created(Command("сборы"))
    async def list_active(event: MessageCreated) -> None:
        people_count = await context.chat_people_count(event)
        parts = []
        for item in active_fundraisers():
            fund = item.fundraiser
            description = f"\n{fund.description}" if fund.description else ""
            parts.append(
                f"#{fund.id} 💰 {fund.title} — собираем по {context.rubles(fund.target_kopecks)}, "
                f"👥 сдали {item.paid_count} из {people_count}, "
                f"собрано {context.rubles(item.total_kopecks)}{description}"
            )
        await context.reply(event, "\n\n".join(parts) if parts else "Активных сборов пока нет.")

    @dispatcher.message_created(Command("мои"))
    async def my_payments(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        items = [
            f"#{fund.id} {fund.title}: {'оплачено' if paid else 'не оплачено'}"
            for fund, paid in user_payments(user)
        ]
        await context.reply(event, "\n".join(items) if items else "Сборов пока нет.")

    @dispatcher.message_created(Command("помощь"))
    async def help_command(event: MessageCreated) -> None:
        await context.reply(
            event,
            "Команды:\n/сборы — активные сборы\n/мои — мои отметки\n"
            "/оплатил ID — отметить или снять оплату\n/помощь — эта справка\n"
            "Для казначея: /создать Название | сумма | описание, /список, "
            "/отчет [ID], /закрыть ID\n"
            "Для администратора: /казначей ID, /архив, /восстановить ID",
        )

    @dispatcher.message_created(Command("оплатил"))
    async def mark_payment(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        try:
            fundraiser_id = int(event.message.body.text.split(maxsplit=1)[1])
            fundraiser = Fundraiser.get_by_id(fundraiser_id)
            paid = set_payment(user, fundraiser)
        except (IndexError, ValueError, Fundraiser.DoesNotExist) as error:
            await context.reply(
                event, f"Не удалось отметить оплату: {error or 'укажите ID сбора'}."
            )
            return
        await context.reply(event, "✅ Оплата отмечена." if paid else "↩️ Отметка об оплате снята.")

