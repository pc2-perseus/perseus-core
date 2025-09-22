from datetime import datetime
from typing import Any

from ..Rule import Rule
from ..Validation import Validation
from .Input import Input


class DatetimeInput(Input):
    """
    This class represents a datetime input.

    :param identifier: The identifier of the form element.
    :type identifier: str
    :param label: The displayed form label for the form element.
    :type label: str | None
    :param helper_text: Text displayed below the form element.
    :type helper_text: str | None
    :param value: The default value. Will be used as initial value if set.
    :type value: str | None
    :param visibility: A set of rules to decide if this element should be visible or not.
    :type visibility: list[Rule] | None
    :param required: If the field must have been filled out before submission.
    :type required: bool | None
    """

    identifier: str
    label: str | None
    helper_text: str | None
    value: str | None

    def __init__(
        self,
        identifier: str,
        label: str | None = None,
        helper_text: str | None = None,
        value: datetime | None = None,
        required: bool | None = None,
        visibility: list[Rule] | None = None,
        validation: list[Validation] | None = None,
    ):
        self.identifier = identifier
        self.label = label
        self.helper_text = helper_text
        self.value = value if value is None else value.strftime("%Y-%m-%d %H:%M:%S")
        self.required = required
        self.visibility = visibility
        self.validation = validation

    def json_repr(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "type": "datetime",
            "id": self.identifier,
        }
        if self.label is not None:
            obj["label"] = self.label
        if self.helper_text is not None:
            obj["helperText"] = self.helper_text
        if self.value is not None:
            obj["value"] = self.value
        if self.required is not None:
            obj["required"] = self.required
        if self.visibility is not None:
            obj["visibility"] = [rule.json_repr() for rule in self.visibility]
        if self.validation is not None:
            obj["validation"] = [
                validation_item.json_repr() for validation_item in self.validation
            ]
        return obj
