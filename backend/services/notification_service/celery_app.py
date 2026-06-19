"""Celery application configuration for async task processing."""
from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure
import logging

logger = logging.getLogger(__name__)

# Create Celery app
celery_app = Celery(
    "notification-service",
    broker="redis://redis:6379/1",
    backend="redis://redis:6379/2",
)

# Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes hard limit
    task_soft_time_limit=25 * 60,  # 25 minutes soft limit
    worker_max_tasks_per_child=1000,
    worker_prefetch_multiplier=4,
    task_acks_late=True,  # Acknowledge after task completes
    task_reject_on_worker_lost=True,  # Reject if worker dies
)

# Task routes
celery_app.conf.task_routes = {
    "services.notification_service.tasks.send_email": {"queue": "email"},
    "services.notification_service.tasks.send_sms": {"queue": "sms"},
    "services.notification_service.tasks.send_push": {"queue": "push"},
}

celery_app.autodiscover_tasks(["services.notification_service"])

# Result backend configuration
celery_app.conf.result_backend_transport_options = {
    "master_name": "mymaster",
}


@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **extra):
    """Log task execution start."""
    logger.info(f"Task {task.name} ({task_id}) starting")


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, state=None, **extra):
    """Log task execution completion."""
    logger.info(f"Task {task.name} ({task_id}) completed successfully")


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, einfo=None,
                        **extra):
    """Log task execution failure."""
    logger.error(f"Task {sender.name} ({task_id}) failed: {str(exception)}")
