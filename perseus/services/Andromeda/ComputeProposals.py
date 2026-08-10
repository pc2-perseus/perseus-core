import json
from typing import Any

from fastapi import HTTPException

from perseus.datamanager import DatabaseManager, Project
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationParameter,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)
from perseus.state_machine import Path, StateMachine, StateMachineJSONEncoder
from perseus.states.Andromeda import Andromeda

from ...logger import development_logger
from ...security import get_user_from_headers
from ..BaseService import BaseService
from ..ProjectCreate import ProjectCreate


class ComputeProposals(BaseService):
    OPENAPI_SERVICE_PATH = "Andromeda/compute-proposal"

    @classmethod
    def initialize(cls):
        project_response = Project.openapi_documentation_property()

        error_response = [
            EndpointDocumentationProperty(
                "detail", EndpointDocumentationPropertyType.STRING
            )
        ]

        state_response = [
            EndpointDocumentationProperty(
                "success", EndpointDocumentationPropertyType.BOOLEAN
            ),
            EndpointDocumentationProperty(
                "oid", EndpointDocumentationPropertyType.STRING
            ),
            EndpointDocumentationProperty(
                "internal_states",
                EndpointDocumentationPropertyType.ARRAY,
                items=EndpointDocumentationProperty(
                    "items", EndpointDocumentationPropertyType.STRING
                ),
            ),
            EndpointDocumentationProperty(
                "global_states",
                EndpointDocumentationPropertyType.ARRAY,
                items=EndpointDocumentationProperty(
                    "items", EndpointDocumentationPropertyType.STRING
                ),
            ),
        ]

        # GET /all
        get_all_doc = EndpointDocumentation(
            "all", "Get all Andromeda compute proposals for the current user"
        )
        get_all_doc.add_response(
            200,
            "Successfully retrieved all Andromeda compute proposals for the current user",
            [
                EndpointDocumentationProperty(
                    "created",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=project_response,
                ),
                EndpointDocumentationProperty(
                    "submitted",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=project_response,
                ),
            ],
            {"created": [], "submitted": []},
        )
        get_all_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        get_all_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )

        # GET /single
        get_single_doc = EndpointDocumentation(
            "single", "Get a single Andromeda compute proposal"
        )
        get_single_doc.add_parameter(
            EndpointDocumentationParameter(
                "oid",
                description="The object id of the proposal",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_single_doc.add_response(
            200,
            "Compute proposal was retrieved successfully",
            [project_response],
            {
                "_id": "6735c0d3594ba1e5b022def0",
                "abbreviation": "hpc-prf-abc",
                "title": "Example compute proposal",
                "source": {"name": "Andromeda", "foreign_id": "ABC-123"},
            },
        )
        get_single_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        get_single_doc.add_response(
            404,
            "User or proposal not found",
            error_response,
            {"detail": "Proposal not found"},
        )

        # GET /{proposal_oid}
        get_proposal_doc = EndpointDocumentation(
            "{proposal_oid}",
            "Get Andromeda compute proposal lists filtered by proposal id",
        )
        get_proposal_doc.add_parameter(
            EndpointDocumentationParameter(
                "proposal_oid",
                description="The object id of the proposal",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        get_proposal_doc.add_response(
            200,
            "Compute proposals were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "created",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=project_response,
                ),
                EndpointDocumentationProperty(
                    "submitted",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=project_response,
                ),
            ],
            {"created": [], "submitted": []},
        )
        get_proposal_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        get_proposal_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )

        # POST /save
        post_save_doc = EndpointDocumentation(
            "save", "Save an Andromeda compute proposal"
        )
        post_save_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_save_doc.add_response(
            200,
            "Compute proposal was saved successfully",
            [
                EndpointDocumentationProperty(
                    "oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                ),
            ],
            {"oid": "6735c0d3594ba1e5b022def0", "success": True},
        )
        post_save_doc.add_response(
            400,
            "Bad request",
            error_response,
            {"detail": "Bad request"},
        )
        post_save_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        post_save_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )
        post_save_doc.add_response(
            500,
            "Unknown server error",
            error_response,
            {"detail": "Unknown server error"},
        )

        # POST /submit
        post_submit_doc = EndpointDocumentation(
            "submit", "Submit an Andromeda compute proposal"
        )
        post_submit_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                ),
            ],
        )
        post_submit_doc.add_response(
            200,
            "Compute proposal was submitted successfully",
            state_response,
            {
                "success": True,
                "oid": "6735c0d3594ba1e5b022def0",
                "internal_states": ["SUBMITTED"],
                "global_states": ["Andromeda"],
            },
        )
        post_submit_doc.add_response(
            400,
            "Bad request or proposal was already submitted",
            error_response,
            {"detail": "Proposal was already submitted"},
        )
        post_submit_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        post_submit_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )
        post_submit_doc.add_response(
            500,
            "Unknown server error",
            error_response,
            {"detail": "Unknown server error"},
        )

        # POST /claim-pi
        post_claim_pi_doc = EndpointDocumentation(
            "claim-pi", "Claim principal investigator role for an Andromeda proposal"
        )
        post_claim_pi_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "token", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_claim_pi_doc.add_response(
            200,
            "Principal investigator role was claimed successfully",
            state_response,
            {
                "success": True,
                "oid": "6735c0d3594ba1e5b022def0",
                "internal_states": ["CREATED"],
                "global_states": ["Andromeda"],
            },
        )
        post_claim_pi_doc.add_response(
            400,
            "Bad request",
            error_response,
            {"detail": "Bad request"},
        )
        post_claim_pi_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        post_claim_pi_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )
        post_claim_pi_doc.add_response(
            500,
            "Unknown server error",
            error_response,
            {"detail": "Unknown server error"},
        )

        # POST /claim-pc
        post_claim_pc_doc = EndpointDocumentation(
            "claim-pc", "Claim person of contact role for an Andromeda proposal"
        )
        post_claim_pc_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "project_oid", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "token", EndpointDocumentationPropertyType.STRING
                ),
            ],
        )
        post_claim_pc_doc.add_response(
            200,
            "Person of contact role was claimed successfully",
            state_response,
            {
                "success": True,
                "oid": "6735c0d3594ba1e5b022def0",
                "internal_states": ["CREATED"],
                "global_states": ["Andromeda"],
            },
        )
        post_claim_pc_doc.add_response(
            400,
            "Bad request",
            error_response,
            {"detail": "Bad request"},
        )
        post_claim_pc_doc.add_response(
            403,
            "Forbidden",
            error_response,
            {"detail": "Forbidden"},
        )
        post_claim_pc_doc.add_response(
            404,
            "User not found",
            error_response,
            {"detail": "User not found"},
        )
        post_claim_pc_doc.add_response(
            500,
            "Unknown server error",
            error_response,
            {"detail": "Unknown server error"},
        )

        # DELETE /{proposal_oid}
        delete_doc = EndpointDocumentation(
            "{proposal_oid}", "Delete an Andromeda compute proposal"
        )
        delete_doc.add_parameter(
            EndpointDocumentationParameter(
                "proposal_oid",
                description="The object id of the proposal to delete",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                required=True,
            )
        )
        delete_doc.add_response(
            200,
            "Compute proposal was deleted successfully",
            [
                EndpointDocumentationProperty(
                    "success", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"success": True},
        )
        delete_doc.add_response(
            400,
            "Bad request or proposal cannot be deleted",
            error_response,
            {"detail": "Cannot delete submitted proposal"},
        )
        delete_doc.add_response(
            403,
            "Username not found in headers",
            error_response,
            {"detail": "Username not found in headers"},
        )
        delete_doc.add_response(
            404,
            "User, project or proposal not found",
            error_response,
            {"detail": "Proposal not found"},
        )
        delete_doc.add_response(
            500,
            "Failed to delete project",
            error_response,
            {"detail": "Failed to delete project"},
        )

        ComputeProposals.add_get_documentation(get_all_doc)
        ComputeProposals.add_get_documentation(get_single_doc)
        ComputeProposals.add_get_documentation(get_proposal_doc)
        ComputeProposals.add_post_documentation(post_save_doc)
        ComputeProposals.add_post_documentation(post_submit_doc)
        ComputeProposals.add_post_documentation(post_claim_pi_doc)
        ComputeProposals.add_post_documentation(post_claim_pc_doc)
        ComputeProposals.add_delete_documentation(delete_doc)

    @classmethod
    def handle_get(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        oid: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:

        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        if path == "single":
            project = db_manager.get_item(
                Project,
                oid=oid,
            )

            if project is None:
                raise HTTPException(status_code=404, detail="Proposal not found")

            if str(user.db_id) not in [
                project.principal_investigator_id,
                project.person_of_contact_id,
                (
                    project.custom_fields["andromeda_last_update_by"]
                    if "andromeda_last_update_by" in project.custom_fields
                    else ""
                ),
            ]:
                raise HTTPException(status_code=404, detail="Proposal not found")

            return project.json_repr()

        if path == "all":
            projects = db_manager.get_items(
                Project,
                search_filter={
                    "$or": [
                        {"principal_investigator_id": str(user.db_id)},
                        {"person_of_contact_id": str(user.db_id)},
                        {"custom_fields.andromeda_last_update_by": str(user.db_id)},
                    ]
                },
            )

            if projects is None:
                projects = []
        else:
            project = db_manager.get_item(Project, oid=path)
            if project is None:
                projects = []
            else:
                projects = [project]

        created = []
        submitted = []

        for project in projects:
            if (
                project.source is not None
                and project.source.name == "Andromeda"
                and "Andromeda" in project.state_machine.current_states()
            ):
                if "CREATED" in Andromeda.get_current_internal_states(project):
                    created.append(project)
                else:
                    submitted.append(project)

        return {
            "created": [p.json_repr() for p in created],
            "submitted": [p.json_repr() for p in submitted],
        }

    @classmethod
    def handle_post(
        cls,
        path: str,
        headers: dict[str, str] | None = None,
        project: dict[str, str] | None = None,
        project_oid: str | None = None,
        token: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        # region Save
        if path == "save":
            if project is None:
                raise HTTPException(status_code=400, detail="Bad request")

            if "custom_fields" not in project:
                project["custom_fields"] = {}
            project["custom_fields"]["andromeda_last_update_by"] = str(user.db_id)

            # if _id is set, we are editing an existing project
            if "_id" in project and project["_id"] is not None:
                try:
                    old_version = db_manager.get_item(Project, oid=project["_id"])

                    if "state_machine" in project:
                        del project["state_machine"]
                    if "source" in project and old_version.source is not None:
                        project["source"]["foreign_id"] = old_version.source.foreign_id

                    new_version = Project.load(
                        **project,
                        state_machine=json.dumps(
                            StateMachine(Path(("Andromeda", None))),
                            cls=StateMachineJSONEncoder,
                        ),
                    )
                    new_version.state_machine = old_version.state_machine

                    if new_version.principal_investigator_id == str(user.db_id):
                        new_version.affiliation_id = user.affiliation_oid

                    oid = db_manager.add_item(new_version)

                    if oid is None:
                        raise HTTPException(
                            status_code=500, detail="Unknown server error"
                        )

                    return {
                        "oid": str(oid),
                        "success": True,
                    }
                except Exception:
                    raise HTTPException(status_code=400, detail="Bad request")
            # _id is not set, we are creating a new project
            else:
                try:
                    oid = ProjectCreate.handle_post(
                        path="create",
                        abbreviation=project["abbreviation"],
                        title=project["title"],
                        project_type=project["project_type"],
                        start=project["start"],
                        end=project["end"],
                        source="Andromeda",
                    )["oid"]

                    if oid is None:
                        raise HTTPException(
                            status_code=500, detail="Unknown server error"
                        )

                    db_project = db_manager.get_item(Project, oid=oid)

                    if db_project is None:
                        raise HTTPException(
                            status_code=500, detail="Unknown server error"
                        )

                    return ComputeProposals.handle_post(
                        path="save",
                        headers=headers,
                        project={**db_project.db_repr(), "_id": oid},
                    )
                except Exception:
                    raise HTTPException(status_code=400, detail="Bad request")
        # endregion

        # region submit
        if path == "submit":
            oid = ComputeProposals.handle_post(
                path="save", headers=headers, project=project
            )["oid"]

            db_project = db_manager.get_item(Project, oid=oid)
            if db_project is None:
                raise HTTPException(status_code=500, detail="Unknown server error")

            if (
                "Andromeda" not in db_project.state_machine.current_states()
                or "SUBMITTED" in Andromeda.get_current_internal_states(db_project)
            ):
                development_logger.info(
                    f"Proposal which was already submitted was submitted again. ID: {db_project._id}"
                )
                raise HTTPException(
                    status_code=400, detail="Proposal was already submitted"
                )

            if db_project.principal_investigator_id == str(user.db_id):
                success = Andromeda.submit_as_principal_investigator(db_project)
            elif db_project.person_of_contact_id == str(user.db_id):
                success = Andromeda.submit_as_person_of_contact(db_project)
            else:
                raise HTTPException(status_code=400, detail="Bad request")

            # reload project to get updated state
            db_project = db_manager.get_item(Project, oid=oid)
            return {
                "success": success,
                "oid": str(db_project.db_id),
                "internal_states": Andromeda.get_current_internal_states(db_project),
                "global_states": db_project.state_machine.current_states(),
            }
        # endregion

        # region claim-pi
        if path == "claim-pi":
            if project_oid is None or token is None:
                raise HTTPException(status_code=400, detail="Bad request")

            db_project = db_manager.get_item(Project, oid=project_oid)
            if db_project is None:
                raise HTTPException(status_code=500, detail="Unknown server error")

            success = Andromeda.claim_principal_investigator(db_project, user, token)
            db_project = db_manager.get_item(Project, oid=project_oid)

            return {
                "success": success,
                "oid": str(db_project.db_id),
                "internal_states": Andromeda.get_current_internal_states(db_project),
                "global_states": db_project.state_machine.current_states(),
            }
        # endregion

        # region claim-pc
        if path == "claim-pc":
            if project_oid is None or token is None:
                raise HTTPException(status_code=400, detail="Bad request")

            db_project = db_manager.get_item(Project, oid=project_oid)
            if db_project is None:
                raise HTTPException(status_code=500, detail="Unknown server error")

            success = Andromeda.claim_person_of_contact(db_project, user, token)
            db_project = db_manager.get_item(Project, oid=project_oid)

            return {
                "success": success,
                "oid": str(db_project.db_id),
                "internal_states": Andromeda.get_current_internal_states(db_project),
                "global_states": db_project.state_machine.current_states(),
            }
        # endregion

    @classmethod
    def handle_delete(
        cls, path: str, headers: dict[str, str] | None = None, **kwargs
    ) -> dict[str, Any]:

        if not path:
            raise HTTPException(status_code=400, detail="Proposal ID is required")

        user = get_user_from_headers(headers)
        if user is None:
            raise HTTPException(status_code=403, detail="Forbidden")

        db_manager = DatabaseManager()

        project_obj = db_manager.get_item(Project, oid=path)
        if project_obj is None:
            raise HTTPException(status_code=404, detail="Project not found")

        custom_fields = project_obj.custom_fields or {}

        allowed_user_ids = {
            str(value)
            for value in (
                project_obj.principal_investigator_id,
                project_obj.person_of_contact_id,
                custom_fields.get("andromeda_last_update_by"),
            )
            if value is not None
        }

        if str(user.db_id) not in allowed_user_ids:
            raise HTTPException(status_code=404, detail="Proposal not found")

        current_states = project_obj.state_machine.current_states()
        internal_states = Andromeda.get_current_internal_states(project_obj)

        if (
            project_obj.source is not None
            and "Andromeda" in current_states
            and "SUBMITTED" in internal_states
        ):
            development_logger.error(
                f"Attempt to delete submitted proposal with ID: {project_obj._id}"
            )
            raise HTTPException(
                status_code=400,
                detail="Cannot delete submitted proposal",
            )

        deleted = db_manager.delete_item(project_obj)
        if deleted is not True:
            development_logger.error(
                f"Failed to delete project with ID: {project_obj._id}"
            )
            raise HTTPException(status_code=500, detail="Failed to delete project")

        development_logger.info(
            f"Project with ID {project_obj._id} deleted by user {user.db_id}"
        )
        return {"success": True}
