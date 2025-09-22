from perseus.datamanager import ResourcePriority, DatabaseManager


def mock_priorities():
    db_manager = DatabaseManager()

    priorities = [
        ResourcePriority(priority_id="low", value=-10),
        ResourcePriority(priority_id="normal", value=0),
        ResourcePriority(priority_id="high", value=10),
    ]

    for priority in priorities:
        db_manager.add_item(priority)
