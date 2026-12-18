from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "production"
    max_bot_token: str = ""
    admin_ids: str = ""
    database_path: Path = Path("data/max_fundraise.sqlite3")
    encryption_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def administrator_ids(self) -> set[int]:
        return {int(value.strip()) for value in self.admin_ids.split(",") if value.strip()}
