from celery import Celery
from server.core.config import config as cfg

celery_app = Celery(
    "resolvequay", broker=cfg.redis_url, include=["server.tasks.email_tasks"]
)

celery_app.conf.update(
    broker_use_ssl={"ssl_cert_reqs": "required"},
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_ignore_result=True,
)
