from typing import Any

from bson import ObjectId
from fastapi import HTTPException

from perseus.security import CoreRoleName
from perseus.datamanager import Project, DatabaseManager, Person
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
    EndpointDocumentationParameter,
)
from .BaseService import BaseService


class ProjectMembers(BaseService):
    @classmethod
    def initialize(cls):
        ProjectMembers.add_permission(CoreRoleName.OWNER)
        ProjectMembers.add_permission(CoreRoleName.CLUSTER_ADMIN)

        # OpenAPI documentation
        # GET /service/ProjectMembers/{project_oid}
        get_doc = EndpointDocumentation("{project_oid}", "Get project members")
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the project",
                required=True,
            )
        )
        get_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="Optional compute project id to scope to a specific compute project",
                required=False,
            )
        )
        get_doc.add_response(
            200,
            "Members were fetched successfully",
            properties=[
                EndpointDocumentationProperty(
                    "persons",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Person.openapi_documentation_property(property_name="items"),
                )
            ],
            example={
                "persons": [
                    {
                        "_id": "68e77f493e6e1605ea1570e0",
                        "files": {},
                        "file_tags": {},
                        "username": "test",
                        "title": "Dr.",
                        "firstname": "Max",
                        "lastname": "Mustermann",
                        "email": "test@example.com",
                        "phone": "null",
                        "homepage": "null",
                        "nationalities": [],
                        "location": "null",
                    },
                    {
                        "_id": "68ff8d3876d6f0d56b94623a",
                        "files": {},
                        "file_tags": {},
                        "username": "gauck",
                        "title": "Prof. hc. Dr. hc.",
                        "firstname": "Jochen",
                        "lastname": "Gauck",
                        "email": "gauck@example.com",
                        "phone": "null",
                        "homepage": "null",
                        "nationalities": [],
                        "location": "null",
                    },
                ]
            },
        )
        get_doc.add_response(404, "No project found with this id.")
        ProjectMembers.add_get_documentation(
            get_doc,
            "Returns the list of members of a project. If 'compute_project' is provided, only members of that compute project are returned.",
        )

        # POST /service/ProjectMembers/{project_oid}
        post_doc = EndpointDocumentation("{project_oid}", "Add a member to a project")
        post_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the project",
                required=True,
            )
        )
        post_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="Optional compute project id to scope to a specific compute project",
                required=False,
            )
        )
        post_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "person_oid", EndpointDocumentationPropertyType.STRING
                )
            ],
        )
        post_doc.add_response(
            200,
            "Member was added successfully",
            properties=[
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            example={"result": True},
        )
        post_doc.add_response(400, "Missing 'person_oid'")
        post_doc.add_response(
            404,
            "Project, person, or compute project was not found",
        )
        post_doc.add_response(500, "Failed to save project")
        ProjectMembers.add_post_documentation(
            post_doc,
            "Adds a person as a project member or compute project member. If the person is already a member, the action is a no-op and still returns result=true.",
        )

        # DELETE /service/ProjectMembers/{project_oid}
        delete_doc = EndpointDocumentation(
            "{project_oid}", "Remove a member from a project"
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the project",
                required=True,
            )
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "person",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The person object id to remove",
                required=True,
            )
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "compute_project",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="Optional compute project id to scope to a specific compute project",
                required=False,
            )
        )
        delete_doc.add_response(
            200,
            "Member was removed successfully",
            properties=[
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            example={"result": True},
        )
        delete_doc.add_response(400, "Missing 'person_oid'")
        delete_doc.add_response(
            404,
            "Project, person, or compute project was not found, or person is not member of project",
        )
        delete_doc.add_response(500, "Failed to save project")
        ProjectMembers.add_delete_documentation(
            delete_doc,
            "Removes a person from the project or from the specified compute project.",
        )

    @classmethod
    def handle_get(
        cls, path: str, compute_project: str | None = None, **kwargs
    ) -> dict[str, Any]:
        project_oid = path

        db_manager = DatabaseManager()
        project = db_manager.get_item(Project, oid=project_oid)

        if project is None:
            raise HTTPException(status_code=404, detail="No project found with this id")

        if compute_project is not None:
            _, compute_project = cls._find_compute_project_with_index(
                project, compute_project
            )

            person_ids = compute_project.member_ids
        else:
            person_ids = project.member_ids

        object_ids = [ObjectId(pid) for pid in person_ids]
        persons = db_manager.get_items(
            Person, search_filter={"_id": {"$in": object_ids}}
        )

        return {"persons": [person.json_repr() for person in persons]}

    @classmethod
    def handle_post(
        cls,
        path: str,
        compute_project: str | None = None,
        person_oid: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()

        # Check if project and person exist
        project = cls._validate_project_exists(db_manager, path)
        _ = cls._validate_person_exists(db_manager, person_oid)

        if compute_project is not None:
            cp_index, compute_project = cls._find_compute_project_with_index(
                project, compute_project
            )

            if person_oid not in compute_project.member_ids:
                project.compute_projects[cp_index].member_ids.append(person_oid)
                cls._save_project_with_validation(db_manager, project)
        else:
            if person_oid not in project.member_ids:
                project.member_ids.append(person_oid)
                cls._save_project_with_validation(db_manager, project)

        return {"result": True}

    @classmethod
    def handle_delete(
        cls,
        path: str,
        person: str | None = None,
        compute_project: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        db_manager = DatabaseManager()

        # Check if project and person exist
        project = cls._validate_project_exists(db_manager, path)
        _ = cls._validate_person_exists(db_manager, person)

        if compute_project is not None:
            cp_index, compute_project = cls._find_compute_project_with_index(
                project, compute_project
            )

            if person in compute_project.member_ids:
                project.compute_projects[cp_index].member_ids.remove(person)
                cls._save_project_with_validation(db_manager, project)
            else:
                raise HTTPException(
                    status_code=404,
                    detail="Person is not a member of this compute project",
                )
        else:
            if person in project.member_ids:
                project.member_ids.remove(person)
                cls._save_project_with_validation(db_manager, project)
            else:
                raise HTTPException(
                    status_code=404, detail="Person is not a member of this project"
                )

        return {"result": True}

    # HELPER METHODS
    @classmethod
    def _validate_project_exists(
        cls, db_manager: DatabaseManager, project_id: str
    ) -> Project:
        """
        Validates that a project exists in the database.

        :param db_manager: The database manager instance
        :param project_id: The project ID to validate
        :return: The project if it exists
        :raises HTTPException: If project is not found
        """
        project = db_manager.get_item(Project, oid=project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="No project found with this id")
        return project

    @classmethod
    def _validate_person_exists(
        cls, db_manager: DatabaseManager, person_oid: str | None
    ) -> Person:
        """
        Validates that a person exists in the database.

        :param db_manager: The database manager instance
        :param person_oid: The person OID to validate
        :return: The person if it exists
        :raises HTTPException: If person_oid is missing or person is not found
        """
        if person_oid is None or person_oid == "":
            raise HTTPException(status_code=400, detail="Missing 'person_oid'")

        person = db_manager.get_item(Person, oid=person_oid)
        if person is None:
            raise HTTPException(status_code=404, detail="No person found with this id")
        return person

    @classmethod
    def _find_compute_project_with_index(
        cls, project: Project, compute_project_oid: str
    ):
        """
        Finds a compute project by ID within a project and returns both the index and the project.

        :param project: The project containing compute projects
        :param compute_project_oid: The compute project ID to find
        :return: Tuple of (index, compute_project)
        :raises HTTPException: If compute project is not found
        """
        for cp_index, cproject in enumerate(project.compute_projects):
            if cproject.compute_project_id == compute_project_oid:
                return cp_index, cproject

        raise HTTPException(
            status_code=404, detail="No compute project found with this id"
        )

    @classmethod
    def _save_project_with_validation(
        cls, db_manager: DatabaseManager, project: Project
    ):
        """
        Saves a project to the database and validates the operation.

        :param db_manager: The database manager instance
        :param project: The project to save
        :raises HTTPException: If save operation fails
        """
        oid = db_manager.add_item(project)
        if oid is None:
            raise HTTPException(status_code=500, detail="Failed to save project")
