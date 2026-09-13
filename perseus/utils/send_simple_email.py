import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from perseus.config import (
    SMTP_SERVER,
    SMTP_SERVER_PORT,
    SMTP_USER,
    SMTP_PASSWORD,
    EMAIL_ADDRESS,
    SMTP_AUTH,
    SMTP_USE_TLS,
)
from perseus.logger import production_logger, development_logger


def send_simple_email(
    to: str,
    subject: str,
    content: str,
    plain_text: str | None = None,
    raise_on_error: bool = False,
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
    except Exception:  # noqa
        production_logger.error("Could not send email '%s' to '%s'", subject, to)
        development_logger.error(
            "Could not send email '%s' to '%s'", subject, to, exc_info=True
        )
        if raise_on_error:
            raise
