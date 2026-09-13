from datetime import datetime, timedelta, timezone

from perseus.config import DEMO_REDUCED_MOCK_DATA
from perseus.datamanager import DatabaseManager, Person, SSHKey


def mock_ssh_keys():
    db_manager = DatabaseManager()

    key_count = 2 if DEMO_REDUCED_MOCK_DATA else 4

    all_persons = (
        db_manager.get_items(
            Person,
            size=key_count,
        )
        or []
    )

    if not all_persons:
        return

    now = datetime.now(tz=timezone.utc)

    ssh_key_data = [
        {
            "name": "Main workstation",
            "pub_ssh_key": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIdemo-main",
            "invalid_at": None,
        },
        {
            "name": "Laptop",
            "pub_ssh_key": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIdemo-laptop",
            "invalid_at": None,
        },
        {
            "name": "Old workstation",
            "pub_ssh_key": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIdemo-expired",
            "invalid_at": now - timedelta(days=30),
        },
        {
            "name": "Temporary access",
            "pub_ssh_key": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIdemo-temporary",
            "invalid_at": now + timedelta(days=30),
        },
    ]

    key_count = min(
        key_count,
        len(all_persons),
        len(ssh_key_data),
    )

    for index in range(key_count):
        person = all_persons[index]
        key_data = ssh_key_data[index]

        db_manager.add_item(
            SSHKey(
                name=key_data["name"],
                pub_ssh_key=key_data["pub_ssh_key"],
                created_at=now - timedelta(days=index),
                invalid_at=key_data["invalid_at"],
                person_oid=str(person.db_id),
            )
        )
