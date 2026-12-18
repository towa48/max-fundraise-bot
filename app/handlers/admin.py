from maxapi.types import Command, MessageCreated

from ..database import User
from ..services import get_or_create_user
from .common import HandlerContext


def register_admin_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("казначей"))
    async def appoint_treasurer(event: MessageCreated) -> None:
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if user.id not in context.settings.administrator_ids:
            await context.reply(event, "Назначать казначея может только администратор.")
            return
        try:
            treasurer_id = int(event.message.body.text.split(maxsplit=1)[1])
            treasurer = User.get_by_id(treasurer_id)
        except (IndexError, ValueError, User.DoesNotExist) as error:
            await context.reply(event, f"Пользователь не найден: {error or 'укажите ID'}.")
            return
        User.update(is_treasurer=False).execute()
        User.update(is_treasurer=True).where(User.id == treasurer.id).execute()
        await context.reply(event, f"✅ {treasurer.name} назначен казначеем.")

