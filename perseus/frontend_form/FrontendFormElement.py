# pylint: disable=R0903
from abc import ABC, abstractmethod
from typing import Any

from .Rule import Rule


class FrontendFormElement(ABC):
    """
    This class represents an abstract frontend form element.

    :param visibility: A set of rules to decide if this element should be visible or not.
    :type visibility: list[Rule] | None
    """

    visibility: list[Rule] | None

    @abstractmethod
    def json_repr(self) -> dict[str, Any]:
        """
        Creates a JSON representation of the frontend form element.

        :return: The JSON representation of the frontend form element.
        :rtype: dict[str, Any]
        """
        return {}
