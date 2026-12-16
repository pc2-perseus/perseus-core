import re
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
from importlib.resources import files
from typing import Final

from perseus.config import (
    CENTER_ABBREVIATION,
    CENTER_LOGO_URL,
    CENTER_NAME,
)
from perseus.datamanager import DatabaseManager, Person
from perseus.datamanager.AndromedaConfiguration import (
    DEFAULT_PRIMARY_COLOR,
    AndromedaConfiguration,
)

from .send_simple_email import send_simple_email


@dataclass(frozen=True, slots=True)
class _EmailTemplateDefinition:
    """Defines an email template and its ordered content placeholders."""

    filename: str
    content_placeholders: tuple[str, ...]


_EMAIL_TEMPLATE_DEFINITIONS: Final[
    dict[tuple[bool, bool], _EmailTemplateDefinition]
] = {
    (False, False): _EmailTemplateDefinition(
        filename="email.html",
        content_placeholders=("content",),
    ),
    (True, False): _EmailTemplateDefinition(
        filename="email_alert.html",
        content_placeholders=(
            "text_pre_alert",
            "text_post_alert",
        ),
    ),
    (False, True): _EmailTemplateDefinition(
        filename="email_cta.html",
        content_placeholders=(
            "text_pre_cta",
            "text_post_cta",
        ),
    ),
    (True, True): _EmailTemplateDefinition(
        filename="email_alert_cta.html",
        content_placeholders=(
            "text_pre_alert",
            "text_post_alert",
            "text_post_cta",
        ),
    ),
}

_PRIMARY_COLOR_TOKEN: Final = "var(--perseus-primary-color)"
_PERSEUS_URL: Final = "https://perseus-project.pc2.uni-paderborn.de/"
_PLACEHOLDER_PATTERN: Final = re.compile(r"{{([a-zA-Z_][a-zA-Z0-9_]*)}}")


def _get_primary_color() -> str:
    configuration = DatabaseManager().get_item(AndromedaConfiguration)

    if configuration is None:
        return DEFAULT_PRIMARY_COLOR

    primary_color = (
        configuration.theme.get("palette", {}).get("primary", {}).get("main")
    )

    return primary_color if isinstance(primary_color, str) else DEFAULT_PRIMARY_COLOR


class _HTMLToPlainTextParser(HTMLParser):
    """Converts HTML email content into readable plain text."""

    _BLOCK_TAGS: Final = {
        "div",
        "h1",
        "h2",
        "h3",
        "li",
        "p",
        "table",
        "tr",
    }

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        if tag == "br":
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._BLOCK_TAGS:
            self._parts.append("\n")

    def get_text(self) -> str:
        lines = [" ".join(line.split()) for line in "".join(self._parts).splitlines()]

        return "\n".join(line for line in lines if line)


def _validate_parameter_pair(
    first_parameter_name: str,
    first_parameter_value: str | None,
    second_parameter_name: str,
    second_parameter_value: str | None,
) -> None:
    """
    Validates that two related optional parameters are supplied together.

    :param first_parameter_name: Name of the first parameter
    :type first_parameter_name: str
    :param first_parameter_value: Value of the first parameter
    :type first_parameter_value: str | None
    :param second_parameter_name: Name of the second parameter
    :type second_parameter_name: str
    :param second_parameter_value: Value of the second parameter
    :type second_parameter_value: str | None
    """
    if (first_parameter_value is None) != (second_parameter_value is None):
        raise ValueError(
            f"{first_parameter_name} and {second_parameter_name} "
            "must either both be set or both be None"
        )


def _resolve_recipient(to: Person | str) -> tuple[str, str]:
    """
    Resolves the recipient email address and greeting.

    :param to: Person object or email address
    :type to: Person | str
    :return: Recipient email address and greeting
    :rtype: tuple[str, str]
    """
    if isinstance(to, Person):
        greeting = f"Hello {to.firstname}," if to.firstname else "Hello,"
        return to.email, greeting

    if isinstance(to, str):
        recipient = to.strip()

        if not recipient:
            raise ValueError("The recipient email address cannot be empty")

        return recipient, "Hello,"

    raise TypeError("to must be a Person object or an email address")


def _split_content(
    content: str | list[str],
    number_of_parts: int,
) -> tuple[str, ...]:
    """
    Splits the content around an alert and/or CTA button.

    Missing content parts are filled with empty strings. Additional content
    items are combined into the final content section.

    :param content: Email content
    :type content: str | list[str]
    :param number_of_parts: Number of content sections required
    :type number_of_parts: int
    :return: Content divided into the required number of sections
    :rtype: tuple[str, ...]
    """
    if isinstance(content, str):
        content_parts = [content]
    elif isinstance(content, list):
        content_parts = content.copy()
    else:
        raise TypeError("content must be a string or a list of strings")

    if not all(isinstance(part, str) for part in content_parts):
        raise TypeError("All content items must be strings")

    if not content_parts:
        content_parts = [""]

    if len(content_parts) > number_of_parts:
        content_parts = content_parts[: number_of_parts - 1] + [
            "<br><br>".join(content_parts[number_of_parts - 1 :])
        ]

    content_parts.extend([""] * (number_of_parts - len(content_parts)))

    return tuple(content_parts)


def _load_template(filename: str) -> str:
    """
    Loads an HTML email template from the email_templates directory.

    :param filename: Name of the template file
    :type filename: str
    :return: Template content
    :rtype: str
    """
    return (
        files("perseus.utils")
        .joinpath("email_templates")
        .joinpath(filename)
        .read_text(encoding="utf-8")
    )


def _render_template(
    template_definition: _EmailTemplateDefinition,
    replacements: dict[str, str],
) -> str:
    """
    Replaces all placeholders in an HTML email template.

    :param template_definition: Definition of the template to render
    :type template_definition: _EmailTemplateDefinition
    :param replacements: Placeholder values
    :type replacements: dict[str, str]
    :return: Rendered HTML content
    :rtype: str
    """
    template = _load_template(template_definition.filename)
    placeholders = set(_PLACEHOLDER_PATTERN.findall(template))
    missing_placeholders = placeholders - replacements.keys()

    if missing_placeholders:
        missing = ", ".join(sorted(missing_placeholders))
        raise RuntimeError(f"Missing values for template placeholders: {missing}")

    rendered_template = template.replace(
        _PRIMARY_COLOR_TOKEN,
        _get_primary_color(),
    )

    for placeholder in placeholders:
        rendered_template = rendered_template.replace(
            f"{{{{{placeholder}}}}}",
            replacements[placeholder],
        )

    return rendered_template


def _html_to_plain_text(content: str) -> str:
    """
    Converts HTML content into plain text.

    :param content: HTML content
    :type content: str
    :return: Plain-text representation
    :rtype: str
    """
    parser = _HTMLToPlainTextParser()
    parser.feed(content)

    return parser.get_text()


def _build_plain_text(
    greeting: str,
    content_parts: tuple[str, ...],
    alert_header: str | None,
    alert_content: str | None,
    cta_button_text: str | None,
    cta_button_url: str | None,
    year: int,
) -> str:
    """
    Creates the plain-text alternative of the HTML email.

    :param greeting: Recipient greeting
    :type greeting: str
    :param content_parts: Divided email content
    :type content_parts: tuple[str, ...]
    :param alert_header: Optional alert header
    :type alert_header: str | None
    :param alert_content: Optional alert content
    :type alert_content: str | None
    :param cta_button_text: Optional CTA button text
    :type cta_button_text: str | None
    :param cta_button_url: Optional CTA button URL
    :type cta_button_url: str | None
    :param year: Current year
    :type year: int
    :return: Plain-text email content
    :rtype: str
    """
    sections = [greeting]
    content_index = 0

    sections.append(_html_to_plain_text(content_parts[content_index]))
    content_index += 1

    if alert_header is not None and alert_content is not None:
        sections.extend(
            [
                _html_to_plain_text(alert_header),
                _html_to_plain_text(alert_content),
                _html_to_plain_text(content_parts[content_index]),
            ]
        )
        content_index += 1

    if cta_button_text is not None and cta_button_url is not None:
        sections.extend(
            [
                f"{cta_button_text}: {cta_button_url}",
                _html_to_plain_text(content_parts[content_index]),
            ]
        )

    sections.append(
        f"This email was automatically generated by PERSEUS: {_PERSEUS_URL}"
    )
    sections.append(f"© {year} {CENTER_NAME}".rstrip())

    return "\n\n".join(section for section in sections if section)


def send_html_template_mail(
    to: Person | str,
    subject: str,
    content: str | list[str],
    alert_header: str | None = None,
    alert_content: str | None = None,
    cta_button_text: str | None = None,
    cta_button_url: str | None = None,
    raise_on_error: bool = False,
    *,
    reply_to: str | None = None,
) -> None:
    """
    Sends an HTML email using one of the pre-built PERSEUS templates.

    :param to: Person object or email address to which the email is sent
    :type to: Person | str
    :param subject: Subject of the email
    :type subject: str
    :param content: Email content. List items are divided by the alert
        and/or CTA button.
    :type content: str | list[str]
    :param alert_header: Optional alert heading
    :type alert_header: str | None
    :param alert_content: Optional highlighted alert content
    :type alert_content: str | None
    :param cta_button_text: Optional CTA button text
    :type cta_button_text: str | None
    :param cta_button_url: Optional CTA button URL
    :type cta_button_url: str | None
    :param raise_on_error: Passed through to `send_simple_email` - if True,
        a failure to send raises instead of being logged and swallowed
    :type raise_on_error: bool
    :param reply_to: Optional Reply-To address or comma-separated addresses.
        Overrides EMAIL_REPLY_TO when provided and not empty.
        Falls back to EMAIL_REPLY_TO when None or empty.
    :type reply_to: str | None
    """
    _validate_parameter_pair(
        "alert_header",
        alert_header,
        "alert_content",
        alert_content,
    )
    _validate_parameter_pair(
        "cta_button_text",
        cta_button_text,
        "cta_button_url",
        cta_button_url,
    )

    recipient, greeting = _resolve_recipient(to)

    has_alert = alert_header is not None
    has_cta = cta_button_text is not None

    template_definition = _EMAIL_TEMPLATE_DEFINITIONS[(has_alert, has_cta)]

    content_parts = _split_content(
        content,
        len(template_definition.content_placeholders),
    )

    year = datetime.now(tz=timezone.utc).year

    replacements = {
        "subject": escape(subject),
        "greeting": escape(greeting),
        "center_name": escape(CENTER_NAME),
        "center_abbreviation": escape(CENTER_ABBREVIATION),
        "center_logo_url": escape(CENTER_LOGO_URL, quote=True),
        "year": str(year),
    }

    replacements.update(
        dict(
            zip(
                template_definition.content_placeholders,
                content_parts,
                strict=True,
            )
        )
    )

    if has_alert:
        replacements.update(
            {
                "alert_header": escape(alert_header or ""),
                "alert_content": alert_content or "",
            }
        )

    if has_cta:
        replacements.update(
            {
                "cta_button_text": escape(cta_button_text or ""),
                "cta_button_url": escape(
                    cta_button_url or "",
                    quote=True,
                ),
            }
        )

    html_content = _render_template(
        template_definition,
        replacements,
    )

    plain_text = _build_plain_text(
        greeting=greeting,
        content_parts=content_parts,
        alert_header=alert_header,
        alert_content=alert_content,
        cta_button_text=cta_button_text,
        cta_button_url=cta_button_url,
        year=year,
    )

    send_simple_email(
        to=recipient,
        subject=subject,
        content=html_content,
        plain_text=plain_text,
        raise_on_error=raise_on_error,
        reply_to=reply_to,
    )
