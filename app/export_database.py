"""Export the SQLite database to a SQL script."""

import sqlite3
from datetime import datetime
from pathlib import Path

from .config import Settings


def export_database(database_path: Path, output_directory: Path | None = None) -> Path:
    if not database_path.exists():
        raise FileNotFoundError(f"База данных не найдена: {database_path}")

    output_directory = output_directory or Path.cwd()
    output_directory.mkdir(parents=True, exist_ok=True)
    output_path = output_directory / f"db_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"

    with sqlite3.connect(database_path) as connection:
        dump = "\n".join(connection.iterdump()) + "\n"
    output_path.write_text(dump, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    settings = Settings()
    print(export_database(settings.database_path))
