"""Encryption helpers for user-provided data."""

import base64
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_SIZE = 32
NONCE_SIZE = 12
VERSION_PREFIX = "v1:"

_key: bytes | None = None


def configure_encryption(encoded_key: str) -> None:
    global _key

    try:
        key = base64.urlsafe_b64decode(encoded_key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as error:
        raise ValueError("ENCRYPTION_KEY должен быть URL-safe Base64-ключом.") from error
    if len(key) != KEY_SIZE:
        raise ValueError("ENCRYPTION_KEY должен декодироваться ровно в 32 байта.")
    _key = key


def generate_encryption_key() -> str:
    """Generate a URL-safe Base64 AES-256 key."""
    return base64.urlsafe_b64encode(secrets.token_bytes(KEY_SIZE)).decode("ascii")


def _encryption_key() -> bytes:
    if _key is None:
        raise RuntimeError("Шифрование не настроено. Вызовите configure_encryption().")
    return _key


def encrypt(value: str) -> str:
    nonce = secrets.token_bytes(NONCE_SIZE)
    ciphertext = AESGCM(_encryption_key()).encrypt(nonce, value.encode("utf-8"), None)
    payload = base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")
    return f"{VERSION_PREFIX}{payload}"


def decrypt(value: str) -> str:
    if not value.startswith(VERSION_PREFIX):
        return value
    try:
        payload = base64.urlsafe_b64decode(value.removeprefix(VERSION_PREFIX))
        nonce, ciphertext = payload[:NONCE_SIZE], payload[NONCE_SIZE:]
        return AESGCM(_encryption_key()).decrypt(nonce, ciphertext, None).decode("utf-8")
    except (InvalidTag, ValueError, UnicodeError) as error:
        raise ValueError("Не удалось расшифровать значение.") from error


def migrate_legacy_values(database, table: str, column: str) -> None:
    rows = database.execute_sql(f'SELECT id, "{column}" FROM "{table}"').fetchall()
    for row_id, value in rows:
        if not value.startswith(VERSION_PREFIX):
            database.execute_sql(
                f'UPDATE "{table}" SET "{column}" = ? WHERE id = ?',
                (encrypt(value), row_id),
            )


if __name__ == "__main__":
    print(generate_encryption_key())
