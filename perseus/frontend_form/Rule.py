# pylint: disable=R0903
from typing import Any


class Rule:
    empty_fields: list[str] | None = None
    filled_fields: list[str] | None = None
    expressions: list[str] | None = None
    external: str | None = None

    def __init__(
        self,
        empty_fields: list[str] | None = None,
        filled_fields: list[str] | None = None,
        expressions: list[str] | None = None,
        external: str | None = None,
    ):
        self.empty_fields = empty_fields
        self.filled_fields = filled_fields
        self.expressions = expressions
        self.external = external

    def json_repr(self) -> dict[str, Any]:
        """
        Creates a JSON representation of the Rule.

        :return: The JSON representation of the Rule.
        :rtype: dict[str, Any]
        """
        obj: dict[str, str | list[str]] = {}
        if self.empty_fields is not None:
            obj["emptyFields"] = self.empty_fields
        if self.filled_fields is not None:
            obj["filledFields"] = self.filled_fields
        if self.expressions is not None:
            obj["expressions"] = self.expressions
        if self.external is not None:
            obj["external"] = self.external
        return obj
