from datetime import datetime, timezone

from perseus.datamanager import (
    DatabaseManager,
    Notification,
    NotificationType,
    UserSettingValue,
    Role,
)
from perseus.security import CoreRoleName
from perseus.security.ldap import ldap_data


def add_notification(
    role: CoreRoleName, title: str, content: str, send_at: datetime | None = None
) -> bool:
    """
    Adds a new notification that has to be sent to a specific user group.

    :param role: The group of users who should be notified
    :type role: CoreRoleName
    :param title: The title of the notification
    :type title: str
    :param content: The content of the notification
    :type content: str
    :param send_at: When the notification should be sent
    :type send_at: datetime | None
    :return: If the notification was added successfully to the queue
    :rtype: bool
    """
    db_manager = DatabaseManager()
    all_user_settings = db_manager.get_items(UserSettingValue)
    if all_user_settings is None:
        return False
    role_data = db_manager.get_item(Role, search_filter={"name": role.value})
    if role_data is None:
        return False
    activated_notifications = []
    for user in map(
        lambda f: f.user,
        filter(
            lambda s: s.setting_id == "NOTIFICATIONS" and s.value, all_user_settings
        ),
    ):
        if user in role_data.users:
            activated_notifications.append(user)
            continue
        ldap_data_fetch = ldap_data(user)
        if "groups" in ldap_data_fetch and any(
            g for g in role_data.groups if g in ldap_data_fetch["groups"]
        ):
            activated_notifications.append(user)
    response = True

    for notification_type in NotificationType:
        for item in [
            s
            for s in all_user_settings
            if s.setting_id == f"NOTIFICATIONS_{notification_type.value}"
            and s.user in activated_notifications
        ]:
            oid = db_manager.add_item(
                Notification(
                    title=title,
                    content=content,
                    notification_type=notification_type,
                    to=item.value,
                    send_at=(
                        datetime.now(tz=timezone.utc) if send_at is None else send_at
                    ),
                )
            )
            if oid is None:
                response = False
    return response
