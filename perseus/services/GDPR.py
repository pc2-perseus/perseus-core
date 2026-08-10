import json
from typing import Any
import pathlib
import os
from uuid import uuid4
import shutil

from perseus.security import CoreRoleName
from perseus.datamanager import (
    DatabaseManager,
    Project,
    Role,
    Person,
    Organization,
    Institute,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationParameter,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class GDPR(BaseService):
    @classmethod
    def add_permission(cls, role: CoreRoleName | str) -> bool:
        db_manager = DatabaseManager()
        role = db_manager.get_item(
            Role,
            search_filter={
                "name": role.value if isinstance(role, CoreRoleName) else role
            },
        )
        if role is None:
            return False
        role.add_permission("GET", f"/service/{cls.__name__}/*")
        role.add_permission("GET", "/file/*")
        role.add_permission("POST", f"/service/{cls.__name__}/*")
        role.add_permission("DELETE", f"/service/{cls.__name__}/*")
        oid = db_manager.add_item(role)
        return oid is not None

    @classmethod
    def initialize(cls):
        GDPR.add_permission(CoreRoleName.OWNER)
        GDPR.add_permission(CoreRoleName.PRIVACY_MANAGER)

        get_check_doc = EndpointDocumentation(
            "check", "Check GDPR service availability"
        )
        get_check_doc.add_response(
            200,
            "GDPR service check completed successfully",
            [],
            {},
        )
        GDPR.add_get_documentation(get_check_doc)

        get_doc = EndpointDocumentation(
            "{person_id}", "Create ZIP containing GDPR information"
        )
        get_doc.add_response(
            200,
            "GDPR export file id was created successfully",
            [
                EndpointDocumentationProperty(
                    "file_id",
                    EndpointDocumentationPropertyType.STRING,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
            {"file_id": "GDPR_Jon_Doe_4402675f-15de-4611-b170-b26df5226837"},
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                name="person_id",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
                description="The object id of the person whose GDPR export ZIP should be created.",
            )
        )

        GDPR.add_get_documentation(get_doc)

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        # pylint: disable=R0914,R0915
        if path == "check":
            return {}
        db_manager = DatabaseManager()
        files = []
        person = db_manager.get_item(Person, oid=path)
        if person is None:
            return {"file_id": None}
        files.extend([(name, person.files[name]) for name in person.files.keys()])
        person_dict = person.db_repr()
        del person_dict["_id"]
        del person_dict["files"]
        del person_dict["file_tags"]
        raw_projects = db_manager.get_items(
            Project,
            {
                "$or": [
                    {"principal_investigator_id": str(person.db_id)},
                    {"person_of_contact_id": str(person.db_id)},
                ]
            },
        )
        if raw_projects is None:
            return {"file_id": None}
        projects = []
        for project in raw_projects:
            project_dict = project.db_repr()
            files.extend([(name, project.files[name]) for name in project.files.keys()])
            del project_dict["_id"]
            del project_dict["files"]
            del project_dict["file_tags"]
            project_dict["principal_investigator"] = (
                db_manager.get_item(Person, oid=project.principal_investigator_id)
                if project.principal_investigator_id is not None
                else None
            )
            if project_dict["principal_investigator"] is not None:
                project_dict["principal_investigator"] = project_dict[
                    "principal_investigator"
                ].db_repr()
                del project_dict["principal_investigator"]["_id"]
            del project_dict["principal_investigator_id"]
            project_dict["person_of_contact"] = (
                db_manager.get_item(Person, oid=project.person_of_contact_id)
                if project.person_of_contact_id is not None
                else None
            )
            if project_dict["person_of_contact"] is not None:
                project_dict["person_of_contact"] = project_dict[
                    "person_of_contact"
                ].db_repr()
                del project_dict["person_of_contact"]["_id"]
            del project_dict["person_of_contact_id"]
            project_dict["affiliation"] = (
                db_manager.get_item(Institute, oid=project.affiliation_id)
                if project.affiliation_id is not None
                else None
            )
            del project_dict["affiliation_id"]
            if project_dict["affiliation"] is not None:
                project_dict["affiliation"] = project_dict["affiliation"].db_repr()
                project_dict["affiliation"]["organization"] = db_manager.get_item(
                    Organization, oid=project_dict["affiliation"]["organization_id"]
                )
                del project_dict["affiliation"]["_id"]
                del project_dict["affiliation"]["organization_id"]
                if project_dict["affiliation"]["organization"] is not None:
                    project_dict["affiliation"]["organization"] = project_dict[
                        "affiliation"
                    ]["organization"].db_repr()
                    del project_dict["affiliation"]["organization"]["_id"]
            projects.append(project_dict)

        file_id = f"GDPR_{person.firstname}_{person.lastname}_{str(uuid4())}"
        os.mkdir(f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}")
        for file in files:
            handler = db_manager.get_file(file[1])
            path = f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}/{str(uuid4())}_{handler.filename}"
            with open(path, "wb") as f:
                f.write(handler.read())
        with open(
            f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}/{str(uuid4())}_person.json",
            "w",
            encoding="utf-8",
        ) as f:
            f.write(json.dumps(person_dict))
        with open(
            f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}/{str(uuid4())}_projects.json",
            "w",
            encoding="utf-8",
        ) as f:
            f.write(json.dumps(projects))
        final_path = f"{pathlib.Path(__file__).parent.resolve()}/../temp/{file_id}"
        shutil.make_archive(final_path, "zip", final_path)
        shutil.rmtree(final_path)

        return {"file_id": file_id}
