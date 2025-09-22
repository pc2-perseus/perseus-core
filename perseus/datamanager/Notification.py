from dataclasses import dataclass
from datetime import datetime
from typing import Any
from enum import Enum

from perseus.datamanager.DatabaseItem import DatabaseItem


class NotificationType(Enum):
    EMAIL = "EMAIL"


@dataclass(kw_only=True)
class Notification(DatabaseItem):
    """
    This class represents a notification that has not been sent yet.

    :param title: The title of the notification
    :type title: str
    :param content: The content of the notification
    :type content: str
    :param notification_type: Which type of notification will be sent
    :type notification_type: NotificationType
    :param to: The recipient (depends on notification_type)
    :type to: str
    :param send_at: When to send the notification
    :type send_at: datetime
    """

    title: str
    content: str
    notification_type: NotificationType
    to: str
    send_at: datetime

    def db_repr(self) -> dict[str, Any]:
        data: dict[str, Any] = self.__dict__.copy()
        data["notification_type"] = self.notification_type.value
        data["send_at"] = self.send_at.isoformat()
        return data

    @classmethod
    def load(cls, **kwargs) -> "Notification":
        kwargs["send_at"] = datetime.fromisoformat(kwargs["send_at"])
        kwargs["notification_type"] = NotificationType(kwargs["notification_type"])
        return Notification(**kwargs)
