from abc import ABC, abstractmethod


class EmailFormatter(ABC):
    @abstractmethod
    def format(self, text: str | None) -> str | None:
        pass
