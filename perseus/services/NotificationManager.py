from datetime import datetime, timezone
import inspect

from perseus.security import CoreRoleName
from perseus.datamanager import (
    DatabaseManager,
    NotificationType,
    Notification,
    FrontendMenuItem,
)
from perseus.utils import (
    add_cronjob,
    send_simple_email,
    add_user_setting,
)
from perseus.frontend_form import CheckboxInput, EmailInput, Rule
from perseus.logger import development_logger
import perseus.states

from .BaseService import BaseService


class NotificationManager(BaseService):
    @classmethod
    def initialize(cls):
        NotificationManager.add_permission(CoreRoleName.OWNER)

        add_user_setting(
            "NOTIFICATIONS",
            "Allow notifications",
            CheckboxInput(
                identifier="NOTIFICATIONS", label="Allow notifications", value=False
            ),
        )
        add_user_setting(
            f"NOTIFICATIONS_{NotificationType.EMAIL.value}",
            "Email for notifications",
            EmailInput(
                identifier=f"NOTIFICATIONS_{NotificationType.EMAIL.value}",
                label="Email for notifications",
                value=None,
                visibility=[Rule(expressions=["{{[NOTIFICATIONS]}}"])],
            ),
        )

        def send_notifications():
            db_manager = DatabaseManager()
            notifications = db_manager.get_items(Notification)
            if notifications is not None:
                now = datetime.now(tz=timezone.utc)
                for notification in notifications:
                    if notification.send_at <= now:
                        match notification.notification_type:
                            case NotificationType.EMAIL:
                                send_simple_email(
                                    notification.to,
                                    notification.title,
                                    notification.content,
                                )
                        db_manager.delete_item(notification)

        def collecting_frontend_notifications():
            db_manager = DatabaseManager()
            for item in inspect.getmembers(perseus.states, inspect.isclass):
                if (
                    issubclass(item[1], perseus.states.BaseState)
                    and not item[0] == perseus.states.BaseState.__name__
                ):
                    frontend_menu_item = db_manager.get_item(
                        FrontendMenuItem, search_filter={"id": item[0]}
                    )
                    try:
                        frontend_menu_item.notifications = item[1].get_notifications()
                        db_manager.add_item(frontend_menu_item)
                    except AttributeError:
                        pass
                    except Exception:  # noqa
                        development_logger.warning(
                            "Cannot set notifications for state %s",
                            item[0],
                            exc_info=True,
                        )

        add_cronjob(send_notifications, "* * * * *")
        add_cronjob(collecting_frontend_notifications, "* * * * *")
