from pathlib import Path
import json

from perseus.datamanager import (
    DatabaseManager,
    Organization,
    Institute,
    Location,
    Country,
)


def mock_affiliations():
    db_manager = DatabaseManager()
    with open(str(Path(__file__).parent) + "/mock_organizations.json") as f:
        data = json.load(f)

    for org in data:
        oid = db_manager.add_item(
            Organization(
                name=org["name"],
                location=Location(
                    street=org["location"]["street"],
                    city=org["location"]["city"],
                    state=org["location"]["state"],
                    postal_code=org["location"]["postal_code"],
                    country=Country[org["location"]["country"]],
                ),
            )
        )
        if oid is not None:
            for ins in org["institutions"]:
                db_manager.add_item(Institute(name=ins, organization_id=str(oid)))
