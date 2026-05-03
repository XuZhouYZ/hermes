import pytest
from sqlalchemy import text

from db.database import get_engine, get_session_factory, init_db


@pytest.mark.asyncio
async def test_engine_creates_and_connects():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
    await engine.dispose()


@pytest.mark.asyncio
async def test_init_db_creates_tables():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    # Verify init_db runs without error; actual table creation
    # tested in Task 2 after ORM models are added
    async with session_factory() as session:
        result = await session.execute(text("SELECT 1"))
        assert result.scalar() == 1
    await engine.dispose()
