from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "production"
    max_bot_token: str = ""
    admin_ids: str = ""
    allowed_chat_ids: str = ""
    database_path: Path = Path("data/max_fundraise.sqlite3")
    encryption_key: str = ""
    s3_backup_enabled: bool = False
    s3_endpoint: str = ""
    s3_bucket: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def administrator_ids(self) -> set[int]:
        return {int(value.strip()) for value in self.admin_ids.split(",") if value.strip()}

    @property
    def allowed_chats(self) -> set[int]:
        return {int(value.strip()) for value in self.allowed_chat_ids.split(",") if value.strip()}
