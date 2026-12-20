"""Decrypt an encrypted SQL database backup."""

import argparse
from pathlib import Path

from .config import Settings
from .crypto import configure_encryption, decrypt_bytes
from .s3_backup import BACKUP_ASSOCIATED_DATA


def decrypt_backup(
    input_path: Path,
    output_path: Path,
    encryption_key: str | None = None,
) -> Path:
    if encryption_key is None:
        settings = Settings()
        encryption_key = settings.encryption_key
    if not encryption_key:
        raise ValueError("ENCRYPTION_KEY обязателен для расшифровки бэкапа.")
    configure_encryption(encryption_key)
    output_path.write_bytes(
        decrypt_bytes(input_path.read_bytes(), BACKUP_ASSOCIATED_DATA)
    )
    return output_path


def _default_output_path(input_path: Path) -> Path:
    if input_path.name.endswith(".sql.enc"):
        return input_path.with_name(input_path.name.removesuffix(".enc"))
    return input_path.with_name(f"{input_path.name}.sql")


def main() -> None:
    parser = argparse.ArgumentParser(description="Расшифровать SQL-бэкап.")
    parser.add_argument("input", type=Path, help="Путь к файлу .sql.enc")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Путь для расшифрованного SQL-файла",
    )
    arguments = parser.parse_args()
    output_path = decrypt_backup(
        arguments.input,
        arguments.output or _default_output_path(arguments.input),
    )
    print(output_path)


if __name__ == "__main__":
    main()
