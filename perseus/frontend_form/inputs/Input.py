from abc import ABC

from ..FrontendFormElement import FrontendFormElement
from ..Validation import Validation


class Input(FrontendFormElement, ABC):
    validation: list[Validation] | None
    required: bool | None
