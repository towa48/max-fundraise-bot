import sqlite3
from pathlib import Path

from app.export_database import export_database


def test_export_database_creates_timestamped_sql_file(tmp_path: Path):
    database_path = tmp_path / "database.sqlite3"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        connection.execute("INSERT INTO users (name) VALUES ('Иван')")

    output_path = export_database(database_path, tmp_path)
    output = output_path.read_text(encoding="utf-8")

    assert output_path.name.startswith("db_")
    assert output_path.name.endswith(".sql")
    assert len(output_path.stem) == len("db_20261219_135100")
    assert "CREATE TABLE users" in output
    assert "Иван" in output
