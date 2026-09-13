from datetime import datetime, timedelta, timezone

from perseus.config import DEMO_REDUCED_MOCK_DATA
from perseus.datamanager import DatabaseManager, Notification
from perseus.datamanager.Notification import NotificationType


def mock_notifications():
    db_manager = DatabaseManager()
    now = datetime.now(tz=timezone.utc)

    notifications = [
        Notification(
            title="Compute project approved",
            content="Your compute project has been approved and is ready to use.",
            notification_type=NotificationType.EMAIL,
            to="demo.user@example.com",
            send_at=now + timedelta(minutes=5),
        ),
        Notification(
            title="Resource usage reminder",
            content="Your compute project is approaching its allocated resource limit.",
            notification_type=NotificationType.EMAIL,
            to="project.owner@example.com",
            send_at=now + timedelta(hours=1),
        ),
        Notification(
            title="Support ticket updated",
            content="There is a new update on your support ticket.",
            notification_type=NotificationType.EMAIL,
            to="support.user@example.com",
            send_at=now + timedelta(days=1),
        ),
        Notification(
            title="Project expiration reminder",
            content="Your compute project will expire soon.",
            notification_type=NotificationType.EMAIL,
            to="project.member@example.com",
            send_at=now + timedelta(days=2),
        ),
    ]

    if DEMO_REDUCED_MOCK_DATA:
        notifications = notifications[:2]

    for notification in notifications:
        db_manager.add_item(notification)
