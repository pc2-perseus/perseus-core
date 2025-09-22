from typing import Any

from .FrontendFormElement import FrontendFormElement


class FrontendFormPage:
    _items: list[FrontendFormElement]
    title: str | None

    def __init__(self, *items: FrontendFormElement, title: str | None = None):
        self._items = list(items)
        self.title = title

    def add_items(self, *items: FrontendFormElement):
        """
        Adds frontend form elements to the page.

        :param items: The elements to add.
        :type items: FrontendFormElement
        """
        self._items.extend(list(items))

    def json_repr(self) -> dict[str, Any]:
        """
        Creates a JSON representation of the frontend form page.

        :return: The JSON representation of the frontend form page.
        :rtype: dict[str, Any]
        """
        obj: dict[str, Any] = {"items": [item.json_repr() for item in self._items]}
        if self.title is not None:
            obj["title"] = self.title
        return obj
