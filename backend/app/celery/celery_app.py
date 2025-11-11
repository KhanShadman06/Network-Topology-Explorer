from celery import Celery
from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "network_topology",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.celery.tasks"]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    task_soft_time_limit=240,  # 4 minutes
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
)

# Periodic tasks schedule
celery_app.conf.beat_schedule = {
    "device-polling": {
        "task": "app.celery.tasks.poll_devices",
        "schedule": settings.POLLING_INTERVAL,
    },
    "topology-refresh": {
        "task": "app.celery.tasks.refresh_topology",
        "schedule": settings.DISCOVERY_INTERVAL,
    },
    "metrics-collection": {
        "task": "app.celery.tasks.collect_metrics",
        "schedule": settings.METRICS_INTERVAL,
    },
}
