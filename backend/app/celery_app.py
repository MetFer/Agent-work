from __future__ import annotations

from celery import Celery

from app.settings import settings


celery_app = Celery(
    "agent_workbench",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_default_queue="agent_workbench",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
)

# Autodiscover tasks
celery_app.autodiscover_tasks(["app.worker"])
