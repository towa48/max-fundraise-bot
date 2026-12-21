from types import SimpleNamespace

from maxapi.enums.chat_type import ChatType

from app.handlers.common import HandlerContext


def test_is_dialog_checks_message_recipient_type():
    event = SimpleNamespace(
        message=SimpleNamespace(
            recipient=SimpleNamespace(chat_type=ChatType.DIALOG),
        ),
    )

    assert HandlerContext.is_dialog(event)
