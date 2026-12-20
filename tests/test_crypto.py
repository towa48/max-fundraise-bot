import base64

import pytest

from app.crypto import configure_encryption, decrypt, decrypt_bytes, encrypt, encrypt_bytes

TEST_KEY = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="


def test_encrypt_and_decrypt_uses_nonce_and_authentication_tag():
    configure_encryption(TEST_KEY)

    encrypted = encrypt("Имя участника")
    payload = base64.urlsafe_b64decode(encrypted.removeprefix("v1:"))

    assert encrypted.startswith("v1:")
    assert len(payload) >= 12 + 16
    assert decrypt(encrypted) == "Имя участника"
    assert encrypt("Имя участника") != encrypted


def test_encrypt_and_decrypt_bytes_supports_associated_data():
    configure_encryption(TEST_KEY)
    associated_data = b"max-fundraise-bot:sql-backup:v1"
    sql_dump = b"CREATE TABLE test (id INTEGER PRIMARY KEY);\n"
    encrypted = encrypt_bytes(sql_dump, associated_data)

    assert decrypt_bytes(encrypted, associated_data) == sql_dump
    with pytest.raises(ValueError, match="Не удалось расшифровать"):
        decrypt_bytes(encrypted, b"wrong-context")
