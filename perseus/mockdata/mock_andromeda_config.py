from pathlib import Path
import json

from perseus.datamanager import DatabaseManager, AndromedaConfiguration


def mock_andromeda_config():
    db_manager = DatabaseManager()
    with open(str(Path(__file__).parent) + "/mock_andromeda_config.json") as f:
        data = json.load(f)

    db_manager.add_item(
        AndromedaConfiguration(
            enabled_modules=data["enabled_modules"],
            module_configurations=data["module_configurations"],
            theme=data.get("theme", {}),
            icon_sm=data.get("icon_sm"),
            icon_lg=data.get("icon_lg"),
        )
    )
