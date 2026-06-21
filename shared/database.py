import asyncpg
import os


async def get_db_connection() -> asyncpg.Connection:
    return await asyncpg.connect(os.environ["DATABASE_URL"])
