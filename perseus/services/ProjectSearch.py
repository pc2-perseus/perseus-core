import re
from typing import Any
from datetime import datetime, timezone, timedelta
from itertools import groupby, chain
import inspect

from bson import ObjectId

from perseus.datamanager import (
    DatabaseManager,
    Person,
    Organization,
    Project,
    Institute,
    Role,
    SearchFilter,
    Cluster,
    Resource,
    dfg_classifications,
)
from perseus.security import CoreRoleName
from perseus.utils import add_cronjob
import perseus.states
from .PersonSearch import PersonSearch

from .BaseService import BaseService
from ..documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationParameter,
    EndpointDocumentationPropertyType,
)


class ProjectSearch(BaseService):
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
        role.add_permission("POST", "/file/project/*")
        role.add_permission("POST", f"/service/{cls.__name__}/*")
        role.add_permission("DELETE", f"/service/{cls.__name__}/*")
        oid = db_manager.add_item(role)
        return oid is not None

    @classmethod
    def initialize(cls):
        ProjectSearch.add_permission(CoreRoleName.OWNER)
        ProjectSearch.add_permission(CoreRoleName.FORMAL_REVIEWER)
        ProjectSearch.add_permission(CoreRoleName.TECHNICAL_REVIEWER)
        ProjectSearch.add_permission(CoreRoleName.REVIEW_MANAGER)
        ProjectSearch.add_permission(CoreRoleName.SUPPORT_L1)
        ProjectSearch.add_permission(CoreRoleName.SUPPORT_L2)
        ProjectSearch.add_permission(CoreRoleName.SUPPORT_L3)
        ProjectSearch.add_permission(CoreRoleName.SCIENTIFIC_SUPPORT)
        ProjectSearch.add_permission(CoreRoleName.CLUSTER_ADMIN)
        ProjectSearch.add_permission(CoreRoleName.PRIVACY_MANAGER)
        ProjectSearch.add_frontend_menu_item("Project Search", "FindInPage")

        # OpenAPI documentation
        # GET /service/ProjectSearch/filters
        get_filters_doc = EndpointDocumentation(
            "filters", "Get available project search filters"
        )
        get_filters_doc.add_response(
            200,
            "The list of available filters was fetched successfully",
            properties=[
                EndpointDocumentationProperty(
                    "filters",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            EndpointDocumentationProperty(
                                "filter_id", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "name", EndpointDocumentationPropertyType.STRING
                            ),
                            EndpointDocumentationProperty(
                                "options",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=EndpointDocumentationProperty(
                                    "items",
                                    EndpointDocumentationPropertyType.OBJECT,
                                    properties=[
                                        EndpointDocumentationProperty(
                                            "label",
                                            EndpointDocumentationPropertyType.STRING,
                                        ),
                                        EndpointDocumentationProperty(
                                            "value",
                                            EndpointDocumentationPropertyType.STRING,
                                            EndpointDocumentationPropertyType.NUMBER,
                                            EndpointDocumentationPropertyType.BOOLEAN,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),
            ],
            example={
                "filters": [
                    {
                        "filter_id": "project_type",
                        "name": "Project type",
                        "options": [
                            {"label": "large", "value": "large"},
                            {"label": "small", "value": "small"},
                        ],
                    },
                    {
                        "filter_id": "scientific_field",
                        "name": "Scientific field",
                        "options": [
                            {
                                "label": "2016/101-05 (Egyptology and Ancient Near Eastern Studies)",
                                "value": "2016/101-05",
                            },
                            {
                                "label": "2016/104-01 (General and Comparative Linguistics, Typology, Non-European Languages)",
                                "value": "2016/104-01",
                            },
                        ],
                    },
                ],
            },
        )
        ProjectSearch.add_get_documentation(
            get_filters_doc,
            "Returns the list of available filter definitions for the project search UI.",
        )

        # GET /service/ProjectSearch/{project_oid}
        get_project_doc = EndpointDocumentation(
            "{project_oid}", "Get a project by object id"
        )
        get_project_doc.add_parameter(
            EndpointDocumentationParameter(
                "project_oid",
                parameter_type="path",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="The object id of the project",
                required=True,
            )
        )
        get_project_doc.add_response(
            200,
            "Project was fetched successfully",
            properties=[
                Project.openapi_documentation_property(
                    accept_null=True, property_name="project"
                )
            ],
            example={
                "project": {
                    "_id": "68babb7db148f87712459e45",
                    "abbreviation": "hpc-prf-tfoqcr",
                    "title": "The Future of Quantum Computing",
                    "description": "This is a groundbreaking project with far-reaching applications.",
                    "project_type": "large",
                    "call": "2025-02",
                    "source": {
                        "_id": "null",
                        "files": {},
                        "file_tags": {},
                        "name": "PDF-PROPOSAL",
                        "foreign_id": 10034,
                        "created": "2024-12-06T00:00:00+00:00",
                        "is_followup": "true",
                        "predecessor_id": "68babb7db148f87712459888",
                        "raw": {},
                    },
                    "affiliation_id": "68babb7ab148f87712456ef7",
                    "principal_investigator_id": "68babb7ab148f87712456d8e",
                    "person_of_contact_id": "68babb7ab148f87712456d8e",
                    "member_ids": [],
                    "scientific_fields": [
                        {
                            "_id": "None",
                            "files": {},
                            "file_tags": {},
                            "version": "2016",
                            "subject_id": "105-04",
                            "name": "General and Comparative Literature and Cultural Studies",
                        }
                    ],
                    "start": "2025-01-01T00:00:00+00:00",
                    "end": "2025-12-31T23:59:59+00:00",
                    "requested_resources": [
                        {
                            "_id": "null",
                            "files": {},
                            "file_tags": {},
                            "resource_id": "poseidon_cpu_core_h",
                            "value": 52000000,
                            "start": "2025-01-01T00:00:00+00:00",
                            "end": "2025-12-31T23:59:59+00:00",
                            "compute_project_id": "null",
                            "partitions": [],
                            "overwrites": [],
                            "priority": 0,
                            "blocked": "false",
                        }
                    ],
                    "granted_resources": [
                        {
                            "_id": "null",
                            "files": {},
                            "file_tags": {},
                            "resource_id": "poseidon_cpu_core_h",
                            "value": 52000000,
                            "start": "2025-01-01T00:00:00+00:00",
                            "end": "2025-12-31T23:59:59+00:00",
                            "compute_project_id": "hpc-prf-tfoqcr",
                            "partitions": ["normal", "largemem", "hugemem"],
                            "overwrites": [],
                            "priority": 0,
                            "blocked": "false",
                        }
                    ],
                    "requested_limits": [
                        {
                            "_id": "null",
                            "files": {},
                            "file_tags": {},
                            "limit_id": "cores_per_job",
                            "value": 44,
                            "start": "2025-01-01T00:00:00+00:00",
                            "end": "2025-12-31T23:59:59+00:00",
                            "affected_users": "null",
                            "compute_project_id": "null",
                            "overwrites": [],
                        }
                    ],
                    "granted_limits": [{}],
                    "compute_projects": [
                        {
                            "_id": "null",
                            "files": {},
                            "file_tags": {},
                            "compute_project_id": "hpc-prf-tfoqcr",
                            "custom_fields": {
                                "ldap_group": "hpc-prf-tfoqcr",
                                "slurm_account": "hpc-prf-tfoqcr",
                                "coordinators": "hpc-prf-tfoqcr01",
                                "comment": "",
                            },
                        }
                    ],
                    "publications": [],
                    "data_deletion_periods": [],
                    "state_machine": {
                        "current_states": ["ComputeProjectRunning"],
                        "events": [
                            {
                                "state_id": "InitialState",
                                "value": ["Fetched"],
                                "comment": "Fetched project from source PDF-PROPOSAL",
                                "by": "PERSEUS",
                                "occurred": "2024-12-06T00:02:55+00:00",
                                "state_overwrite": "null",
                            }
                        ],
                        "graph": "stateDiagram-v2\nclassDef currentState fill:#826CC6\n[*] --> InitialState: \nInitialState --> ComputeProjectRunning:::currentState: \nComputeProjectRunning --> Archive: \nArchive --> [*]\n",
                    },
                    "custom_fields": {"principal_investigator": {}},
                    "is_active": "true",
                }
            },
        )
        get_project_doc.add_parameter(
            EndpointDocumentationParameter(
                "action",
                parameter_type="query",
                property_type=EndpointDocumentationPropertyType.STRING,
                description="Optional relation to follow: 'followup' or 'predecessor'",
                required=False,
                enum=["followup", "predecessor"],
            )
        )
        ProjectSearch.add_get_documentation(get_project_doc)

        # POST /service/ProjectSearch/search
        post_search_doc = EndpointDocumentation("search", "Search for projects")
        post_search_doc.request_body = EndpointDocumentationProperty(
            "object",
            EndpointDocumentationPropertyType.OBJECT,
            properties=[
                EndpointDocumentationProperty(
                    "search", EndpointDocumentationPropertyType.STRING
                ),
                EndpointDocumentationProperty(
                    "filters",
                    EndpointDocumentationPropertyType.OBJECT,
                    properties=[
                        EndpointDocumentationProperty(
                            "project_type",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "call",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "source",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "followup",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.BOOLEAN
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "requested_resources",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "granted_resources",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "organization",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "scientific_field",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "state",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                        EndpointDocumentationProperty(
                            "person_oid",
                            EndpointDocumentationPropertyType.ARRAY,
                            items=EndpointDocumentationProperty(
                                "items", EndpointDocumentationPropertyType.STRING
                            ),
                        ),
                    ],
                ),
                EndpointDocumentationProperty(
                    "page", EndpointDocumentationPropertyType.NUMBER
                ),
                EndpointDocumentationProperty(
                    "size", EndpointDocumentationPropertyType.NUMBER
                ),
            ],
        )
        post_search_doc.add_response(
            200,
            "Search was completed successfully",
            properties=[
                EndpointDocumentationProperty(
                    "projects",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Project.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "count", EndpointDocumentationPropertyType.NUMBER
                ),
            ],
            example={"projects": [], "count": 0},
        )
        ProjectSearch.add_post_documentation(
            post_search_doc,
            "Searches for projects by a search string with optional filters and pagination.\n\nPagination: Use 'size' to control the maximum number of projects returned per page and 'page' to select which page to fetch. Pages are zero-based (page=0 is the first page). If omitted, the service returns the first page with a default size. To retrieve the next set of results, increment the page value while keeping the same size.\n\nNotes: The backend first applies the search and filters, then paginates the result set before sorting by start date descending in the response.",
        )

        def collect_search_filter():
            db_manager = DatabaseManager()
            projects = db_manager.get_items(Project)
            all_filters = db_manager.get_items(SearchFilter)
            all_organizations = db_manager.get_items(Organization)

            if projects is None or all_filters is None or all_organizations is None:
                return

            resource_ids_to_display = set(
                [
                    r.resource_id
                    for r in chain.from_iterable(
                        [
                            p.granted_resources
                            for p in list(
                                filter(
                                    lambda p: (
                                        p.is_active
                                        or (
                                            p.source is not None
                                            and p.start is not None
                                            and p.start
                                            > datetime.now(tz=timezone.utc)
                                            - timedelta(days=365)
                                        )
                                    ),
                                    projects,
                                )
                            )
                        ]
                    )
                ]
            )

            available_scientific_fields = list(
                chain.from_iterable(
                    [
                        [
                            (sf.version, sf.subject_id)
                            for sf in project.scientific_fields
                            if sf is not None
                        ]
                        for project in projects
                    ]
                )
            )

            scientific_field_options = []
            for k, v in dfg_classifications.items():
                for k2, v2 in v.items():
                    if (k, k2) in available_scientific_fields:
                        scientific_field_options.append(
                            {"label": f"{k}/{k2} ({v2['name']})", "value": f"{k}/{k2}"}
                        )

            resource_options = []
            for resource_id in resource_ids_to_display:
                resource = db_manager.get_item(
                    Resource, search_filter={"id": resource_id}
                )
                if resource is not None:
                    cluster = db_manager.get_item(
                        Cluster, search_filter={"id": resource.cluster_id}
                    )
                    if cluster is not None:
                        resource_options.append(
                            {
                                "label": f"{cluster.name} {resource.name}",
                                "value": resource_id,
                            }
                        )

            new_filters = [
                SearchFilter(
                    filter_id="project_type",
                    name="Project type",
                    options=sorted(
                        [
                            {"label": s[0], "value": s[1]}
                            for s in set(
                                [
                                    (k, k)
                                    for k, v in groupby(
                                        [
                                            project
                                            for project in projects
                                            if project.project_type is not None
                                            and len(project.project_type) > 0
                                        ],
                                        key=lambda project: project.project_type,
                                    )
                                ]
                            )
                        ],
                        key=lambda x: x["label"],
                    ),
                ),
                SearchFilter(
                    filter_id="call",
                    name="Call",
                    options=sorted(
                        [
                            {"label": s[0], "value": s[1]}
                            for s in set(
                                [
                                    (k, k)
                                    for k, v in groupby(
                                        [
                                            project
                                            for project in projects
                                            if project.call is not None
                                            and len(project.call) > 0
                                        ],
                                        key=lambda project: project.call,
                                    )
                                ]
                            )
                        ],
                        key=lambda x: x["label"],
                        reverse=True,
                    ),
                ),
                SearchFilter(
                    filter_id="source",
                    name="Source",
                    options=sorted(
                        [
                            {"label": s[0], "value": s[1]}
                            for s in set(
                                [
                                    (k, k)
                                    for k, v in groupby(
                                        [
                                            project
                                            for project in projects
                                            if project.source is not None
                                            and len(project.source.name) > 0
                                        ],
                                        key=lambda project: project.source.name,
                                    )
                                ]
                            )
                        ],
                        key=lambda x: x["label"],
                    ),
                ),
                SearchFilter(
                    filter_id="organization",
                    name="Organization",
                    options=sorted(
                        [
                            {"label": org.name, "value": str(org.db_id)}
                            for org in all_organizations
                        ],
                        key=lambda x: x["label"],
                    ),
                ),
                SearchFilter(
                    filter_id="followup",
                    name="Followup proposal",
                    options=[
                        {"label": "Yes", "value": True},
                        {"label": "No", "value": False},
                    ],
                ),
                SearchFilter(
                    filter_id="state",
                    name="Current state",
                    options=sorted(
                        [
                            {"label": item[0], "value": item[0]}
                            for item in inspect.getmembers(
                                perseus.states, inspect.isclass
                            )
                            if (
                                issubclass(item[1], perseus.states.BaseState)
                                and not item[0] == perseus.states.BaseState.__name__
                            )
                        ],
                        key=lambda x: x["label"],
                    ),
                ),
                SearchFilter(
                    filter_id="is_active",
                    name="Is active",
                    options=[
                        {"label": "Yes", "value": True},
                        {"label": "No", "value": False},
                    ],
                ),
                SearchFilter(
                    filter_id="requested_resources",
                    name="Requested resources",
                    options=sorted(resource_options, key=lambda x: x["label"]),
                ),
                SearchFilter(
                    filter_id="granted_resources",
                    name="Granted resources",
                    options=sorted(resource_options, key=lambda x: x["label"]),
                ),
                SearchFilter(
                    filter_id="scientific_field",
                    name="Scientific field",
                    options=scientific_field_options,
                ),
            ]

            to_delete = [
                filter_item
                for filter_item in all_filters
                if (filter_item.filter_id, filter_item.name)
                not in [(new_item.filter_id, new_item.name) for new_item in new_filters]
            ]
            for filter_item in to_delete:
                db_manager.delete_item(filter_item)

            for filter_item in new_filters:
                flag = False
                for existing_item in all_filters:
                    if (
                        not flag
                        and filter_item.filter_id == existing_item.filter_id
                        and filter_item.name == existing_item.name
                    ):
                        existing_item.options = existing_item.options.copy()
                        db_manager.add_item(existing_item)
                        flag = True
                if not flag:
                    db_manager.add_item(filter_item)

        db_manager = DatabaseManager()
        all_filters = db_manager.get_items(SearchFilter)
        if all_filters is not None:
            for item in all_filters:
                db_manager.delete_item(item)
        collect_search_filter()

        add_cronjob(collect_search_filter, "* * * * *")

    @classmethod
    def handle_get(
        cls, path: str, action: str | None = None, **kwargs
    ) -> dict[str, Any]:
        if path == "filters":
            db_manager = DatabaseManager()
            all_filters = db_manager.get_items(SearchFilter)
            if all_filters is None:
                return {"filters": []}
            return {
                "filters": [filter_item.json_repr() for filter_item in all_filters],
            }
        if action is not None:
            db_manager = DatabaseManager()
            project = db_manager.get_item(Project, oid=path)
            if action == "followup":
                if project is None:
                    return {"project": None}
                followup = db_manager.get_item(
                    Project, search_filter={"source.predecessor_id": str(project.db_id)}
                )
                if followup is None:
                    return {"project": None}
                return {"project": followup.json_repr()}
            if action == "predecessor":
                if (
                    project is None
                    or project.source is None
                    or project.source.predecessor_id is None
                ):
                    return {"project": None}
                return ProjectSearch.handle_get(project.source.predecessor_id)
        db_manager = DatabaseManager()
        project = db_manager.get_item(Project, oid=path)
        if project is None:
            return {"project": None}
        return {"project": project.json_repr()}

    @classmethod
    def handle_post(
        cls,
        path: str,
        search: str | None = None,
        filters: dict[str, str | int | float | bool] | None = None,
        page: int | None = None,
        size: int | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0912,R0913,R0914,R0915,R0917,R1702
        db_manager = DatabaseManager()
        if path == "search":
            db_filters = [
                {"abbreviation": {"$regex": re.compile(search, re.I)}},
                {"title": {"$regex": re.compile(search, re.I)}},
                {"description": {"$regex": re.compile(search, re.I)}},
                {"source.foreign_id": {"$regex": re.compile(search, re.I)}},
            ]
            if ObjectId.is_valid(search):
                db_filters.append({"_id": ObjectId(search)})
            search_person_results = PersonSearch.handle_get("search", search=search)
            if "persons" in search_person_results:
                db_filters.extend(
                    [
                        {
                            "principal_investigator_id": {
                                "$in": [
                                    person["_id"]
                                    for person in search_person_results["persons"]
                                ]
                            },
                        },
                        {
                            "person_of_contact_id": {
                                "$in": [
                                    person["_id"]
                                    for person in search_person_results["persons"]
                                ]
                            },
                        },
                        {
                            "member_ids": {
                                "$in": [
                                    person["_id"]
                                    for person in search_person_results["persons"]
                                ]
                            },
                        },
                        {
                            "compute_projects": {
                                "$elemMatch": {
                                    "member_ids": {
                                        "$in": [
                                            person["_id"]
                                            for person in search_person_results[
                                                "persons"
                                            ]
                                        ]
                                    }
                                }
                            }
                        },
                    ]
                )

            custom_filters = []
            filter_current_states = None
            for filter_id, filter_value in filters.items():
                match filter_id:
                    case "project_type" | "call" | "is_active":
                        custom_filters.append({filter_id: {"$in": filter_value}})
                    case "source":
                        custom_filters.append({"source.name": {"$in": filter_value}})
                    case "followup":
                        custom_filters.append(
                            {"source.is_followup": {"$in": filter_value}}
                        )
                    case "requested_resources" | "granted_resources":
                        custom_filters.append(
                            {f"{filter_id}.resource_id": {"$in": filter_value}}
                        )
                    case "organization":
                        all_institutes = db_manager.get_items(
                            Institute,
                            search_filter={"organization_id": {"$in": filter_value}},
                        )
                        if all_institutes is not None:
                            custom_filters.append(
                                {
                                    "affiliation_id": {
                                        "$in": [
                                            str(ins.db_id) for ins in all_institutes
                                        ]
                                    }
                                }
                            )
                    case "scientific_field":
                        filter_dict = {"$or": []}
                        for value in filter_value:
                            version, subject_id = value.split("/", 2)
                            filter_dict["$or"].append(
                                {
                                    "$and": [
                                        {"scientific_fields.version": version},
                                        {
                                            "scientific_fields.subject_id": subject_id,
                                        },
                                    ]
                                }
                            )
                        custom_filters.append(filter_dict)
                    case "state":
                        filter_current_states = filter_value
                    case "person_oid":
                        custom_filters.append(
                            {
                                "$or": [
                                    {
                                        "principal_investigator_id": {
                                            "$in": filter_value
                                        },
                                    },
                                    {
                                        "person_of_contact_id": {"$in": filter_value},
                                    },
                                    {
                                        "member_ids": {"$in": filter_value},
                                    },
                                    {
                                        "compute_projects": {
                                            "$elemMatch": {
                                                "member_ids": {"$in": filter_value}
                                            }
                                        }
                                    },
                                ]
                            }
                        )
            projects = db_manager.get_items(
                Project,
                {"$and": [{"$or": db_filters}, *custom_filters]},
                page=page,
                size=size,
            )
            if projects is None:
                return {"projects": [], "count": 0}

            if filter_current_states is not None:
                projects = list(
                    filter(
                        lambda p: any(
                            s
                            for s in p.state_machine.current_states()
                            if s in filter_current_states
                        ),
                        projects,
                    )
                )

            projects.sort(
                key=lambda p: (
                    p.start if p.start is not None else datetime.now(tz=timezone.utc)
                ),
                reverse=True,
            )
            return {
                "projects": [project.json_repr() for project in projects],
                "count": len(projects),
            }
        return {"projects": [], "count": 0}
