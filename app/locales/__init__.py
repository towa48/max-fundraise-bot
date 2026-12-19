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


class PluralRules:
    def __init__(self, language: str):
        self.language = language

    def category(self, count: int) -> str:
        if self.language == "ru":
            remainder10 = count % 10
            remainder100 = count % 100
            if remainder10 == 1 and remainder100 != 11:
                return "one"
            if remainder10 in (2, 3, 4) and remainder100 not in (12, 13, 14):
                return "few"
            return "many"
        return "one" if count == 1 else "other"


def translate_plural(
    chat: Chat,
    key: str,
    count: int,
    group: str = "messages",
    **kwargs: object,
) -> str:
    locale = TRANSLATIONS[_language(chat)]
    values = locale[group] if group != "messages" else locale
    variants = cast(Mapping[str, Mapping[str, str]], values)[key]
    category = PluralRules(_language(chat)).category(count)
    template = variants.get(category, variants["other"])
    return template.format(**kwargs)


def error_text(chat: Chat, error: BaseException) -> str:
    errors = cast(Mapping[str, str], TRANSLATIONS[_language(chat)]["errors"])
    return errors.get(f"error_{error}", errors["not_found"])
