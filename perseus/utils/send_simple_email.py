import smtplib
from email import policy
from email.message import EmailMessage
from email.utils import formataddr
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from perseus.config import (
    SMTP_SERVER,
    SMTP_SERVER_PORT,
    SMTP_USER,
    SMTP_PASSWORD,
    EMAIL_ADDRESS,
    EMAIL_REPLY_TO,
    SMTP_AUTH,
    SMTP_USE_TLS,
)
from perseus.logger import production_logger, development_logger


def _validate_reply_to(value: str) -> str:
    """Validates and formats Reply-To email addresses."""
    if "\r" in value or "\n" in value:
        raise ValueError("Invalid Reply-To value: CR/LF characters are not allowed")

    if value.rstrip().endswith(","):
        raise ValueError("Invalid Reply-To value: trailing comma")

    message = EmailMessage(policy=policy.default)
    message["Reply-To"] = value

    header = message["Reply-To"]

    if header.defects or not header.addresses:
        raise ValueError("Invalid Reply-To value: malformed email address")

    addresses = []

    for address in header.addresses:
        email_address = address.addr_spec
        local_part, separator, domain = email_address.partition("@")

        if (
            not separator
            or not local_part
            or not domain
            or any(character.isspace() for character in email_address)
        ):
            raise ValueError(
                f"Invalid Reply-To value: malformed email address '{email_address}'"
            )

        addresses.append(formataddr((address.display_name, email_address)))

    return ", ".join(addresses)


def send_simple_email(
    to: str,
    subject: str,
    content: str,
    plain_text: str | None = None,
    raise_on_error: bool = False,
    *,
    reply_to: str | None = None,
):
    """
    Sends a simple email.

    :param to: Where to send the email
    :type to: str
    :param subject: Subject of the email
    :type subject: str
    :param content: HTML content of the email
    :type content: str
    :param plain_text: Optional plain text alternative of the email
    :type plain_text: str | None
    :param raise_on_error: If True, re-raise the failure after logging it
        instead of swallowing it. Defaults to False so existing callers keep
        their current fire-and-forget behavior; callers that need to know
        whether the email actually went out (e.g. a workflow action logging
        its own failure) should set this to True.
    :type raise_on_error: bool
    :param reply_to: Optional Reply-To address or comma-separated addresses.
        Overrides EMAIL_REPLY_TO when provided and not empty.
        Falls back to EMAIL_REPLY_TO when None or empty.
    :type reply_to: str | None
    """
    try:
        # pylint: disable=W0718

        if EMAIL_ADDRESS is None:
            raise RuntimeError(
                "Could not send mail. The EMAIL_ADDRESS needs to be configured"
            )

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to
        effective_reply_to = (reply_to or "").strip() or EMAIL_REPLY_TO

        if effective_reply_to:
            msg["Reply-To"] = _validate_reply_to(effective_reply_to)

        if plain_text is not None:
            msg.attach(MIMEText(plain_text, "plain", "utf-8"))

        msg.attach(MIMEText(content, "html", "utf-8"))
        with smtplib.SMTP(SMTP_SERVER, SMTP_SERVER_PORT) as smtp:
            if SMTP_USE_TLS:
                smtp.starttls()
            if SMTP_AUTH:
                if SMTP_USER is None or SMTP_PASSWORD is None:
                    raise RuntimeError(
                        "Could not authenticate against the SMTP server. Missing user credentials SMTP_USER or SMTP_PASSWORD"
                    )
                smtp.login(SMTP_USER, SMTP_PASSWORD)
            smtp.send_message(msg)
            production_logger.info("Email '%s' sent successfully to %s", subject, to)
    except Exception as exc:  # noqa
        production_logger.error(
            "Could not send email '%s' to '%s': %s",
            subject,
            to,
            exc,
        )
        development_logger.error(
            "Could not send email '%s' to '%s': %s",
            subject,
            to,
            exc,
            exc_info=True,
        )
        if raise_on_error:
            raise
