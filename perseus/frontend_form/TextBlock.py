# pylint: disable=R0903
from typing import Any

from .FrontendFormElement import FrontendFormElement
from .Rule import Rule


class TextBlock(FrontendFormElement):
    """
    This class represents a text element that can display basic text as well as markdown.

    :param content: The content to display. Supports markdown.
    :type content: str
    :param visibility: A set of rules to decide if this element should be visible or not.
    :type visibility: list[Rule] | None
    """

    content: str

    def __init__(self, content: str, visibility: list[Rule] | None = None):
        self.content = content
        self.visibility = visibility

    def json_repr(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "type": "textitem",
            "content": self.content,
        }
        if self.visibility is not None:
            obj["visibility"] = [rule.json_repr() for rule in self.visibility]
        return obj
