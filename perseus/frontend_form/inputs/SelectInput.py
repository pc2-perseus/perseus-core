from typing import Any

from ..Rule import Rule
from ..Validation import Validation
from .Input import Input


class SelectInput(Input):
    """
    This class represents a radio input.

    :param identifier: The identifier of the form element.
    :type identifier: str
    :param options: The provided options from which the user can choose from. The first item of the tuple represents the option label, the second one the corresponding value.
    :type options: list[tuple[str, str]]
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
    options: list[tuple[str, str]]
    label: str | None
    helper_text: str | None
    value: str | None

    def __init__(
        self,
        identifier: str,
        *options: tuple[str, str],
        label: str | None = None,
        helper_text: str | None = None,
        value: str | None = None,
        required: bool | None = None,
        visibility: list[Rule] | None = None,
        validation: list[Validation] | None = None,
    ):
        self.identifier = identifier
        self.options = [option for option in options]
        self.label = label
        self.helper_text = helper_text
        self.value = value
        self.required = required
        self.visibility = visibility
        self.validation = validation

    def json_repr(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "type": "select",
            "id": self.identifier,
            "options": [
                {"label": option[0], "value": option[1]} for option in self.options
            ],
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
