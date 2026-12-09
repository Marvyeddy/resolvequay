import asyncio

from server.external.celery_app import celery_app
from server.external.email import send_email
from server.core.config import config as cfg


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5,
)
def send_verification_email(
    self, recipient: str, full_name: str, verification_url: str
):
    asyncio.run(
        send_email(
            subject=f"Verify your email | {cfg.app_name}",
            recipients=[recipient],
            template_name="email_verification.html",
            template_context={
                "app_name": cfg.app_name,
                "full_name": full_name,
                "verification_url": verification_url,
                "expiry_minutes": cfg.email_token_expire_minutes,
            },
        )
    )
