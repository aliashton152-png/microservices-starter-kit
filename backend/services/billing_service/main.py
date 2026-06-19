"""Billing Service - FastAPI application."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from .config import BillingServiceSettings
from .routes import router as billing_router
from .models import Invoice, Payment
from . import deps
from shared import setup_logging, health_router, MicroserviceException, EventPublisher
from shared.models import Base

logger = logging.getLogger(__name__)
settings = BillingServiceSettings()

# Database setup
engine = None
publisher = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    global engine, publisher

    # Startup
    setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)
    logger.info(f"Starting {settings.SERVICE_NAME}")

    # Initialize database
    engine = create_async_engine(
        settings.async_database_url,
        **settings.get_async_engine_kwargs(),
    )

    deps.async_session_maker = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")

    # Initialize Kafka publisher
    publisher = EventPublisher(settings.KAFKA_BOOTSTRAP_SERVERS)
    deps._publisher = publisher
    try:
        publisher.connect()
        logger.info("Kafka publisher connected")
    except Exception as e:
        logger.warning(f"Failed to connect Kafka publisher: {str(e)}")

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.SERVICE_NAME}")
    if publisher:
        publisher.close()
    if engine:
        await engine.dispose()


# Create FastAPI app
app = FastAPI(
    title="Billing Service",
    description="Microservice for billing and payments",
    version="1.0.0",
    lifespan=lifespan,
)


# Exception handlers
@app.exception_handler(MicroserviceException)
async def microservice_exception_handler(request, exc: MicroserviceException):
    """Handle microservice exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    """Handle validation errors."""
    return JSONResponse(
        status_code=400,
        content={
            "error_code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": exc.errors(),
        },
    )


# Include routers
app.include_router(health_router)
app.include_router(billing_router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.SERVICE_NAME,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.SERVICE_PORT,
    )
