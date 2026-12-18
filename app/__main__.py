import asyncio
import logging

from .main import run

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run())

