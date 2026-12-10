from celery import Celery
from core.config import settings

celery_app = Celery(
    "app",
    broker=settings.redis_broker_url,
    backend=settings.redis_backend_url,
    include=["tasks.ingest"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,  # don't ack until the task actually finishes
    worker_prefetch_multiplier=1,  # avoid one worker hoarding a batch of slow AI calls
    task_reject_on_worker_lost=True,
)
