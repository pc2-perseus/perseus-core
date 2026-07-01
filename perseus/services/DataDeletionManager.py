from datetime import datetime, timezone, timedelta
from typing import Any

from perseus.utils import add_cronjob
from perseus.datamanager import (
    DatabaseManager,
    DataDeletionKey,
    DataDeletionEntry,
    Person,
    Project,
)
from perseus.state_machine import Event
from perseus.logger import production_logger
from perseus.security import CoreRoleName
from perseus.config import (
    DELETE_UNASSIGNED_PERSONS,
    DELETE_UNASSIGNED_PERSONS_CREATION_GRACE_PERIOD,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
    EndpointDocumentationParameterType,
)

from .BaseService import BaseService


class DataDeletionManager(BaseService):
    @classmethod
    def _run_data_deletion(cls):
        db_manager = DatabaseManager()
        entries = db_manager.get_items(DataDeletionEntry)
        for entry in entries:
            if datetime.now(tz=timezone.utc) >= entry.deletion_date:
                project = db_manager.get_item(Project, oid=entry.project_oid)
                if project is None:
                    production_logger.warning(
                        "Tried do delete data from project oid %s - No project found",
                        entry.project_oid,
                    )
                    continue
                match entry.key:
                    case DataDeletionKey.ABBREVIATION:
                        project.abbreviation = None
                    case DataDeletionKey.TITLE:
                        project.title = None
                    case DataDeletionKey.DESCRIPTION:
                        project.description = None
                    case DataDeletionKey.PROJECT_TYPE:
                        project.project_type = None
                    case DataDeletionKey.CALL:
                        project.call = None
                    case DataDeletionKey.SOURCE:
                        project.source = None
                    case DataDeletionKey.SOURCE_RAW:
                        project.source.raw = {}
                    case DataDeletionKey.AFFILIATION:
                        project.affiliation = None
                    case DataDeletionKey.PRINCIPAL_INVESTIGATOR:
                        project.principal_investigator_id = None
                    case DataDeletionKey.PERSON_OF_CONTACT:
                        project.person_of_contact_id = None
                    case DataDeletionKey.MEMBER_IDS:
                        project.member_ids = []
                    case DataDeletionKey.SCIENTIFIC_FIELDS:
                        project.scientific_fields = []
                    case DataDeletionKey.START:
                        project.start = None
                    case DataDeletionKey.END:
                        project.end = None
                    case DataDeletionKey.CUSTOM_FIELDS:
                        project.custom_fields = {}
                project.state_machine.add_event(
                    Event(
                        DataDeletionManager.__name__,
                        value=entry.key.value,
                        comment=f"Deleted {entry.key.name} ({entry.key.value})",
                        by="PERSEUS",
                    )
                )
                project_oid = db_manager.add_item(project)
                if project_oid is None:
                    production_logger.error(
                        "Tried do delete data from project oid %s - Deletion failed",
                        entry.project_oid,
                    )
                    continue
                remove_entry = db_manager.delete_item(entry)
                if remove_entry is None:
                    production_logger.warning(
                        "Cannot remove data deletion entry %s from project oid %s",
                        str(entry.db_id),
                        entry.project_oid,
                    )
                    continue
                production_logger.info(
                    "Successfully deleted %s (%s) from project oid %s",
                    entry.key.name,
                    entry.key.value,
                    entry.project_oid,
                )

        if DELETE_UNASSIGNED_PERSONS:
            count = 0
            all_persons = db_manager.get_items(Person)

            for person in all_persons:
                # check if person is PI, PC oder member of (compute) projects
                filtered_projects = db_manager.get_items(
                    Project,
                    {
                        "$or": [
                            {"principal_investigator_id": str(person.db_id)},
                            {"person_of_contact_id": str(person.db_id)},
                            {"member_ids": str(person.db_id)},
                            {"compute_projects.member_ids": str(person.db_id)},
                        ]
                    },
                )

                # if person is not member of compute_projects and is not PI, PC or member of projects, delete person
                if filtered_projects is not None and len(filtered_projects) == 0:
                    # only delete person if the object was created more than the configured number of days ago
                    if person.created_at < datetime.now(tz=timezone.utc) - timedelta(
                        days=DELETE_UNASSIGNED_PERSONS_CREATION_GRACE_PERIOD
                    ):
                        db_manager.delete_item(person)
                        count += 1

            if count > 0:
                production_logger.info(
                    "Deleted %d unassigned person(s) from the database", count
                )

    @classmethod
    def initialize(cls):
        # pylint: disable=R0912,R0915
        DataDeletionManager.add_permission(CoreRoleName.OWNER)
        DataDeletionManager.add_permission(CoreRoleName.PRIVACY_MANAGER)
        DataDeletionManager.add_frontend_menu_item(
            "Data Deletion Manager", "DeleteSweep"
        )

        add_cronjob(DataDeletionManager._run_data_deletion, "0 */1 * * *")

        get_doc = EndpointDocumentation("entries", "Fetch all data deletion entries")
        get_doc.add_response(
            200,
            "Data deletion entries were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "entries",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=DataDeletionEntry.openapi_documentation_property(),
                )
            ],
            example={
                "entries": [
                    {
                        "_id": "6735c03b9852bdbb6a56683a",
                        "project_oid": "6735c0d3594ba1e5b022def0",
                        "key": DataDeletionKey.PRINCIPAL_INVESTIGATOR.name,
                        "deletion_date": "2024-11-14T09:21:51Z",
                    }
                ]
            },
        )

        delete_doc = EndpointDocumentation(
            "{entry_id}", "Prevent a data deletion entry from executing"
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                name="entry_id",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="The id of the data deletion entry which should be deleted",
            )
        )
        delete_doc.add_response(
            200,
            "Data deletion entry was deleted successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        DataDeletionManager.add_get_documentation(get_doc)
        DataDeletionManager.add_delete_documentation(delete_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        if path == "entries":
            db_manager = DatabaseManager()
            entries = db_manager.get_items(DataDeletionEntry)
            return {
                "entries": [
                    {
                        "_id": str(entry.db_id),
                        "project_oid": entry.project_oid,
                        "key": entry.key.name,
                        "deletion_date": entry.deletion_date.isoformat(),
                    }
                    for entry in entries
                ],
            }
        return {"entries": []}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        db_manager = DatabaseManager()
        entries = db_manager.get_items(DataDeletionEntry)
        if entries is None:
            return {"result": False}
        for entry in entries:
            if str(entry.db_id) == path:
                result = db_manager.delete_item(entry)
                return {"result": bool(result)}
        return {"result": False}
