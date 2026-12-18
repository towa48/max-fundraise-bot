from maxapi.types import Command, MessageCreated

from ..database import User
from ..services import appoint_treasurer as assign_treasurer
from ..services import get_or_create_user
from .common import HandlerContext


def register_admin_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("казначей"))
    async def appoint_treasurer(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if user.id not in context.settings.administrator_ids:
            await context.reply(event, context.error_text(chat, "admin_only"))
            return
        try:
            treasurer_id = int(event.message.body.text.split(maxsplit=1)[1])
            treasurer = User.get_by_id(treasurer_id)
        except (IndexError, ValueError, User.DoesNotExist) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "user_not_found",
                    error=context.error(chat, error)
                    if error
                    else context.validate(chat, "argument_required"),
                ),
            )
            return
        assign_treasurer(chat, treasurer)
        await context.reply(
            event, context.text(chat, "treasurer_assigned", name=treasurer.name)
        )

