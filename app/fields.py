from peewee import CharField

from .crypto import decrypt, encrypt


class EncryptedCharField(CharField):
    def db_value(self, value: str | None) -> str | None:
        return encrypt(value) if value is not None else None

    def python_value(self, value: str | None) -> str | None:
        return decrypt(value) if value is not None else None
