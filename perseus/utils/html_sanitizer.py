import html
from html.parser import HTMLParser
from io import StringIO


class HTMLSanitizer(HTMLParser):
    def __init__(self, allowed_tags=None):
        super().__init__()
        self.allowed_tags = allowed_tags or ["br", "ul", "li", "b", "i"]
        self.output = StringIO()
        self.current_tag = None

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.allowed_tags:
            self.current_tag = tag
            self.output.write(f"<{tag}>")
        else:
            # Escape the tag
            self.output.write(html.escape(f"<{tag}>"))

    def handle_endtag(self, tag):
        if tag.lower() in self.allowed_tags:
            self.current_tag = None
            self.output.write(f"</{tag}>")
        else:
            # Escape the tag
            self.output.write(html.escape(f"</{tag}>"))

    def handle_data(self, data):
        self.output.write(data)

    def get_sanitized_html(self):
        return self.output.getvalue()


def sanitize_html(html_content: str, allowed_tags: list[str] = None) -> str:
    """
    Sanitize HTML content by allowing only specific tags and escaping all others.

    Args:
        html_content (str): The HTML content to sanitize
        allowed_tags (list, optional): Set of allowed HTML tags. Defaults to ['br', 'ul', 'li', 'b', 'i'].

    Returns:
        str: Sanitized HTML content
    """
    if not html_content:
        return html_content

    parser = HTMLSanitizer(allowed_tags)
    parser.feed(html_content)
    return parser.get_sanitized_html()
