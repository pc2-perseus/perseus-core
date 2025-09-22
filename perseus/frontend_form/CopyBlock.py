# pylint: disable=R0903
from typing import Any

from .FrontendFormElement import FrontendFormElement
from .Rule import Rule


class CopyBlock(FrontendFormElement):
    """
    This class represents a read-only text area from which users can copy the content.

    :param identifier: The identifier of the form element.
    :type identifier: str
    :param value: The value that can be copied.
    :type value: str
    :param label: The displayed form label for the form element.
    :type label: str | None
    :param helper_text: Text displayed below the form element.
    :type helper_text: str | None
    :param visibility: A set of rules to decide if this element should be visible or not.
    :type visibility: list[Rule] | None
    """

    identifier: str
    value: str
    label: str | None
    helper_text: str | None

    def __init__(
        self,
        identifier: str,
        value: str,
        label: str | None = None,
        helper_text: str | None = None,
        visibility: list[Rule] | None = None,
    ):
        # pylint: disable=R0913,R0917
        self.identifier = identifier
        self.value = value
        self.label = label
        self.helper_text = helper_text
        self.visibility = visibility

    def json_repr(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "type": "copyitem",
            "id": self.identifier,
            "value": self.value,
        }
        if self.label is not None:
            obj["label"] = self.label
        if self.helper_text is not None:
            obj["helperText"] = self.helper_text
        if self.visibility is not None:
            obj["visibility"] = [rule.json_repr() for rule in self.visibility]
        return obj
