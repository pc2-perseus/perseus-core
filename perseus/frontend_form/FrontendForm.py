from typing import Any

from .FrontendFormElement import FrontendFormElement
from .FrontendFormPage import FrontendFormPage


class FrontendForm:
    pages: list[FrontendFormPage]
    title: str | None
    submit_button: str | None
    submit_endpoint: str | None

    def __init__(
        self,
        *pages: FrontendFormPage,
        title: str | None = None,
        submit_button: str | None = None,
        submit_endpoint: str | None = None,
    ):
        if len(pages) == 0:
            pages = [FrontendFormPage()]
        self.pages = list(pages)
        self.title = title
        self.submit_button = submit_button
        self.submit_endpoint = submit_endpoint

    def add_items(self, *items: FrontendFormElement, page: int = 1) -> bool:
        """
        Adds items to the frontend form.

        :param items: The items to add to the frontend form.
        :type items: FrontendFormElement
        :param page: To which form page the items should be added.
        :type page: int
        :return: If the items were added successfully.
        :rtype: bool
        """
        try:
            self.pages[page - 1].add_items(*items)
            return True
        except IndexError:
            return False

    def json_repr(self) -> dict[str, Any]:
        """
        Creates a JSON representation of the frontend form.

        :return: The JSON representation of the frontend form.
        :rtype: dict[str, Any]
        """
        obj: dict[str, Any] = {"pages": [page.json_repr() for page in self.pages]}
        if self.title is not None:
            obj["title"] = self.title
        if self.submit_button is not None:
            obj["submitButton"] = self.submit_button
        if self.submit_endpoint is not None:
            obj["submitEndpoint"] = self.submit_endpoint
        return obj
