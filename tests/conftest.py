from pathlib import Path

import pytest

from app.crypto import configure_encryption
from app.database import database, initialize_database


@pytest.fixture(autouse=True)
def db(tmp_path: Path):
    configure_encryption("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
    initialize_database(tmp_path / "test.sqlite3")
    yield
    database.close()
