from perseus.config import EMAIL_REPLY_TO
from perseus.utils.send_simple_email import _validate_reply_to


def validate_configuration() -> None:
    """Validate application configuration values."""
    if EMAIL_REPLY_TO:
        _validate_reply_to(EMAIL_REPLY_TO)
