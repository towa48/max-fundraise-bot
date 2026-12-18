from .config import Settings
from .crypto import configure_encryption
from .database import initialize_database

settings = Settings()
if not settings.encryption_key:
    raise ValueError("ENCRYPTION_KEY обязателен для запуска приложения.")
configure_encryption(settings.encryption_key)
initialize_database(settings.database_path)


async def run() -> None:
    if settings.app_env.lower() == "development":
        from .adapters.console import run

        run(settings)
        return
    from .adapters.max import run

    await run(settings)
