import asyncio

from ormar import DatabaseConnection
from sqlalchemy import text

from app.modules.logger import LOGGER


async def check_db_connection(database: DatabaseConnection) -> bool:
    """Checks the actual connection to the database via an SQL query"""
    if not database.is_connected:
        return False

    try:
        engine = database.engine

        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))

        return True
    except Exception as e:
        LOGGER.warning(f"Database connection check failed: {e}")
        return False


async def db_health_check_loop(
    database: DatabaseConnection, interval: int = 30
) -> None:
    """Periodically checks the connection to the database and reconnects if necessary"""
    while True:
        try:
            await asyncio.sleep(interval)

            is_healthy = await check_db_connection(database)

            if not is_healthy:
                LOGGER.warning("Database connection unhealthy, attempting reconnect...")
                try:
                    if database.is_connected:
                        await database.disconnect()
                except Exception as e:
                    LOGGER.warning(f"Error during disconnect: {e}")

                try:
                    await database.connect()
                    LOGGER.info("Database reconnected successfully")
                except Exception as e:
                    LOGGER.error(f"Failed to reconnect to database: {e}")

        except Exception as e:
            LOGGER.error(f"Error in DB health check: {e}")
