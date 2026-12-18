from .config import Settings
from .database import initialize_database

settings = Settings()
initialize_database(settings.database_path)


async def run() -> None:
    if settings.app_env.lower() == "development":
        from .adapters.console import run

        run(settings)
        return
    from .adapters.max import run

    await run(settings)

