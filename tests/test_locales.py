import pytest

from app.locales import translate, translate_plural
from app.services import get_or_create_chat


def test_chat_language_defaults_to_russian_and_is_independent():
    russian_chat = get_or_create_chat(100, "Русский")
    english_chat = get_or_create_chat(200, "English")
    english_chat.language = "en"
    english_chat.save()

    assert russian_chat.language == "ru"
    assert translate(russian_chat, "active_empty") == "Активных сборов пока нет."
    assert translate(russian_chat, "argument_required", group="validate") == "укажите ID сбора"
    assert (
        translate(english_chat, "admin_only", group="errors")
        == "This command is available only to an administrator."
    )
    assert translate(english_chat, "active_empty") == ("There are no active fundraisers.")
    assert (
        translate(russian_chat, "dialog_unsupported", group="errors")
        == "Эта команда доступна только в групповых чатах."
    )


@pytest.mark.parametrize(
    ("count", "expected"),
    ((1, "сдал"), (2, "сдали"), (5, "сдали"), (21, "сдал")),
)
def test_archive_line_uses_russian_plural_rules(count: int, expected: str):
    chat = get_or_create_chat(100, "Чат")

    assert expected in translate_plural(
        chat,
        "archive_line",
        count,
        number=1,
        title="НГ",
        paid=count,
        total="100 ₽",
    )
