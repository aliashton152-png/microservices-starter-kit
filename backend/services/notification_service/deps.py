"""FastAPI dependencies for notification service."""
from sqlalchemy.ext.asyncio import AsyncSession

async_session_maker = None


async def get_db():
    """Get database session."""
    async with async_session_maker() as session:
        yield session
