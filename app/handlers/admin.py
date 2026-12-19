from maxapi.types import ButtonsPayload, CallbackButton, Command, MessageCallback, MessageCreated

from ..database import User
from ..services import (
    appoint_chat_admin,
    chat_treasurers,
    get_or_create_chat,
    get_or_create_user,
    remove_treasurer,
    user_display_name,
)
from ..services import appoint_treasurer as assign_treasurer
from .common import HandlerContext


def register_admin_handlers(context: HandlerContext) -> None:
    @context.dispatcher.message_created(Command("старт"))
    async def start(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        _, created = appoint_chat_admin(chat, user)
        if created:
            await context.reply(event, context.text(chat, "admin_assigned"))
        else:
            await context.reply(event, context.error_text(chat, "admin_already_assigned"))

    @context.dispatcher.message_created(Command("участники"))
    async def list_participants(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_admin(chat, user):
            await context.reply(event, context.error_text(chat, "admin_only"))
            return

        members = []
        marker = None
        while True:
            page = await event.bot.get_chat_members(
                chat_id=event.message.recipient.chat_id,
                marker=marker,
                count=100,
            )
            members.extend(member for member in page.members if not member.is_bot)
            if page.marker is None:
                break
            marker = page.marker

        users = "\n".join(
            context.text(
                chat,
                "chat_participant",
                name=context.max_user_name(member, member.user_id),
                id=member.user_id,
            )
            for member in members
        )
        await event.bot.send_message(
            user_id=user_id,
            text=context.text(chat, "chat_participants", users=users),
        )

    @context.dispatcher.message_created(Command("казначей"))
    async def appoint_treasurer(event: MessageCreated) -> None:
        chat = await context.chat(event)
        user_id, name = context.sender(event)
        user = get_or_create_user(user_id, name)
        if not context.is_admin(chat, user):
            await context.reply(event, context.error_text(chat, "admin_only"))
            return
        argument = event.message.body.text.split(maxsplit=1)
        if len(argument) > 1 and argument[1].split()[0].lower() == "снять":
            remove_arguments = argument[1].split()
            treasurer = None
            if len(remove_arguments) > 1:
                try:
                    treasurer = User.get_by_id(int(remove_arguments[1]))
                except (ValueError, User.DoesNotExist) as error:
                    await context.reply(
                        event,
                        context.error_text(
                            chat,
                            "user_not_found",
                            error=context.error(chat, error),
                        ),
                    )
                    return
                remove_treasurer(chat, treasurer)
                await context.reply(event, context.text(chat, "treasurer_removed"))
                return
            treasurers = chat_treasurers(chat)
            if not treasurers:
                await context.reply(event, context.text(chat, "treasurers_empty"))
                return
            buttons = [
                [
                    CallbackButton(
                        text=user_display_name(chat, treasurer),
                        payload=f"treasurer_remove:{treasurer.id}",
                    )
                ]
                for treasurer in treasurers
            ]
            await event.message.answer(
                context.text(chat, "treasurer_select"),
                attachments=[ButtonsPayload(buttons=buttons).pack()],
            )
            return
        try:
            treasurer_id = int(argument[1])
        except (IndexError, ValueError) as error:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "user_not_found",
                    error=(
                        context.validate(chat, "user_id_required")
                        if isinstance(error, IndexError)
                        else context.error(chat, error)
                    ),
                ),
            )
            return
        member = None
        marker = None
        while True:
            page = await event.bot.get_chat_members(
                chat_id=event.message.recipient.chat_id,
                marker=marker,
                count=100,
            )
            member = next(
                (
                    candidate
                    for candidate in page.members
                    if candidate.user_id == treasurer_id and not candidate.is_bot
                ),
                None,
            )
            if member is not None or page.marker is None:
                break
            marker = page.marker
        if member is None:
            await context.reply(
                event,
                context.error_text(
                    chat,
                    "user_not_found",
                    error=context.error(chat, ValueError("user_not_in_chat")),
                ),
            )
            return
        treasurer = get_or_create_user(
            treasurer_id,
            context.max_user_name(member, treasurer_id),
            first_name=getattr(member, "first_name", None),
            last_name=getattr(member, "last_name", None),
            username=getattr(member, "username", None),
        )
        assign_treasurer(chat, treasurer)
        await context.reply(
            event,
            context.text(chat, "treasurer_assigned", name=user_display_name(chat, treasurer)),
        )

    @context.dispatcher.message_callback()
    async def remove_treasurer_callback(event: MessageCallback) -> None:
        if event.message is None:
            return
        payload = event.callback.payload or ""
        if not payload.startswith("treasurer_remove:"):
            return
        try:
            user_id = int(payload.removeprefix("treasurer_remove:"))
        except ValueError:
            return
        chat_id = event.message.recipient.chat_id
        chat_info = await event.bot.get_chat_by_id(chat_id)
        chat = get_or_create_chat(chat_id, chat_info.title or str(chat_id))
        admin = get_or_create_user(
            event.callback.user.user_id,
            context.max_user_name(event.callback.user, event.callback.user.user_id),
        )
        if not context.is_admin(chat, admin):
            await event.answer(notification=context.error_text(chat, "admin_only"))
            return
        try:
            treasurer = User.get_by_id(user_id)
        except User.DoesNotExist:
            await event.answer(notification=context.error_text(chat, "user_not_found"))
            return
        remove_treasurer(chat, treasurer)
        await event.answer(
            new_text=context.text(chat, "treasurer_removed"),
            attachments=[],
        )
