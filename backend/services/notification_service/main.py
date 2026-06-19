"""Notification Service - FastAPI application."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from .config import NotificationServiceSettings
from .routes import router as notification_router
from .models import Notification
from . import deps
from shared import setup_logging, health_router, MicroserviceException
from shared.models import Base

logger = logging.getLogger(__name__)
settings = NotificationServiceSettings()

# Database setup
engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    global engine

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

    logger.info("Notification Service ready for event consumption")

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.SERVICE_NAME}")
    if engine:
        await engine.dispose()


# Create FastAPI app
app = FastAPI(
    title="Notification Service",
    description="Microservice for sending notifications",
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
app.include_router(notification_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.SERVICE_NAME,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "note": "Run worker with: celery -A notification_service.celery_app worker -l info",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.SERVICE_PORT,
    )
