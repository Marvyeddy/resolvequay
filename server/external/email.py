from copy import copy
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from jinja2 import Environment, FileSystemLoader, select_autoescape
from server.core.config import config as cfg

ENV_TEMPLATE = Path(__file__).resolve().parents[1] / "templates"

mail = ConnectionConfig(
    MAIL_USERNAME=cfg.mail_username,
    MAIL_PASSWORD=cfg.mail_password.get_secret_value(),
    MAIL_PORT=587,
    MAIL_SERVER=cfg.mail_server,
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    MAIL_FROM=cfg.mail_from,
    MAIL_FROM_NAME=cfg.app_name,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
)

template_env = Environment(
    loader=FileSystemLoader(ENV_TEMPLATE),
    autoescape=select_autoescape(
        enabled_extensions=(".html", ".htm", ".xml"),
    ),
)


def render_email_template(
    template_name: str, template_context: dict[str, Any] | None = None
) -> str:
    template = template_env.get_template(template_name)

    context = copy(template_context or {})
    context.setdefault("current_year", datetime.now(UTC).year)

    return template.render(**context)


async def send_email(
    subject: str,
    recipients: list[str],
    template_name: str,
    template_context: dict[str, Any] | None = None,
):

    body = render_email_template(template_name, template_context or {})

    message = MessageSchema(
        subject=subject, recipients=recipients, body=body, subtype=MessageType.html
    )

    fm = FastMail(mail)
    await fm.send_message(message)
