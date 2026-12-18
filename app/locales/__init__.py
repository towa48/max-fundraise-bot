import json
import random
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from ..database import Chat

SUPPORTED_LANGUAGES = ("ru", "en")
LocaleValue = str | list[str]
Locale = Mapping[str, LocaleValue] | Mapping[str, Mapping[str, LocaleValue]]
TRANSLATIONS: Mapping[str, Locale] = {
    language: cast(
        Locale,
        json.loads((Path(__file__).with_name(f"{language}.json")).read_text(encoding="utf-8")),
    )
    for language in SUPPORTED_LANGUAGES
}


def _language(chat: Chat) -> str:
    return chat.language if chat.language in SUPPORTED_LANGUAGES else "ru"


def translate(chat: Chat, key: str, group: str = "messages", **kwargs: object) -> str:
    locale = TRANSLATIONS[_language(chat)]
    values = locale[group] if group != "messages" else locale
    return cast(Mapping[str, str], values)[key].format(**kwargs)


def translate_random(chat: Chat, key: str, group: str = "messages", **kwargs: object) -> str:
    locale = TRANSLATIONS[_language(chat)]
    values = locale[group] if group != "messages" else locale
    value = cast(Mapping[str, LocaleValue], values)[key]
    template = random.choice(value) if isinstance(value, list) else value
    return template.format(**kwargs)


def error_text(chat: Chat, error: BaseException) -> str:
    errors = cast(Mapping[str, str], TRANSLATIONS[_language(chat)]["errors"])
    return errors.get(f"error_{error}", errors["not_found"])
