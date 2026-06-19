"""FastAPI dependencies for billing service."""
from sqlalchemy.ext.asyncio import AsyncSession
from shared import EventPublisher

async_session_maker = None
_publisher = None


async def get_db():
    """Get database session."""
    async with async_session_maker() as session:
        yield session


def get_publisher() -> EventPublisher:
    """Get Kafka event publisher."""
    return _publisher
