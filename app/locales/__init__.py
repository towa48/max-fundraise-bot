import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from ..database import Chat

SUPPORTED_LANGUAGES = ("ru", "en")
Locale = Mapping[str, str] | Mapping[str, Mapping[str, str]]
TRANSLATIONS: Mapping[str, Locale] = {
    language: cast(
        Locale,
        json.loads(
            (Path(__file__).with_name(f"{language}.json")).read_text(
                encoding="utf-8"
            )
        ),
    )
    for language in SUPPORTED_LANGUAGES
}


def _language(chat: Chat) -> str:
    return chat.language if chat.language in SUPPORTED_LANGUAGES else "ru"


def translate(chat: Chat, key: str, group: str = "messages", **kwargs: object) -> str:
    locale = TRANSLATIONS[_language(chat)]
    values = locale[group] if group != "messages" else locale
    return cast(Mapping[str, str], values)[key].format(**kwargs)


def error_text(chat: Chat, error: BaseException) -> str:
    errors = cast(Mapping[str, str], TRANSLATIONS[_language(chat)]["errors"])
    return errors.get(f"error_{error}", errors["not_found"])
