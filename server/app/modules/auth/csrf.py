import hashlib
import hmac
import secrets

from app.core.config import settings


def _get_csrf_token() -> bytes:
    return hmac.new(
        settings.jwt_secret_key.get_secret_value(), b"resolvequay-csrf", hashlib.sha256
    ).digest()


def generate_csrf_token() -> str:
    random_token = secrets.token_urlsafe(32)

    signature = hmac.new(
        _get_csrf_token(), random_token.encode(), hashlib.sha256
    ).hexdigest()

    return f"{random_token}.{signature}"


def validate_csrf_token(token: str) -> bool:
    try:
        random_token, supplied_signature = token.rsplit(".", 1)
    except ValueError:
        return False

    expected_signature = hmac.new(
        _get_csrf_token(), random_token.encode(), hashlib.sha256
    ).hexdigest()

    return bool(random_token) and hmac.compare_digest(
        supplied_signature,
        expected_signature,
    )
