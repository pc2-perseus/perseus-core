from typing import Any

from perseus.security import CoreRoleName
from perseus.datamanager import (
    DatabaseManager,
    Organization,
    Institute,
    Location,
    Country,
    Project,
    Person,
)
from perseus.documentation import (
    EndpointDocumentation,
    EndpointDocumentationProperty,
    EndpointDocumentationPropertyType,
)

from .BaseService import BaseService


class AffiliationManager(BaseService):
    @classmethod
    def initialize(cls):
        AffiliationManager.add_permission(CoreRoleName.OWNER)
        AffiliationManager.add_frontend_menu_item("Affiliations", "Business")

        get_doc = EndpointDocumentation("all", "Get all organizations and institutes")
        get_doc.add_response(
            200,
            "Affiliations were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "affiliations",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=EndpointDocumentationProperty(
                        "items",
                        EndpointDocumentationPropertyType.OBJECT,
                        properties=[
                            Organization.openapi_documentation_property(),
                            EndpointDocumentationProperty(
                                "institutes",
                                EndpointDocumentationPropertyType.ARRAY,
                                items=Institute.openapi_documentation_property(),
                            ),
                        ],
                    ),
                )
            ],
            {
                "affiliations": [
                    {
                        "organization": {
                            "_id": "6734a385088ed7cad3c386f7",
                            "name": "Universität Paderborn",
                            "secondary_names": ["UPB", "Paderborn University"],
                            "location": {
                                "_id": None,
                                "files": {},
                                "file_tags": {},
                                "country": "DE",
                                "state": "NW",
                                "postal_code": "33098",
                                "city": "Paderborn",
                                "street": "Warburger Straße 100",
                            },
                        },
                        "institutes": [
                            {
                                "_id": "6734a385088ed7cad3c38744",
                                "name": "Department Chemie",
                                "secondary_names": ["Department of Chemistry"],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c3874f",
                                "name": "Department Physik",
                                "secondary_names": ["Department of Physics"],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c3876b",
                                "name": "Department Sport & Gesundheit",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c387ab",
                                "name": "Department Taxation, Accounting & Finance",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c3875c",
                                "name": "Department Wirtschaftsinformatik",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38738",
                                "name": "Fakultät für Maschinenbau",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38762",
                                "name": "Fraunhofer ENAS",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38767",
                                "name": "Heinz-Nixdorf-Institut",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38783",
                                "name": "Institut für Anglistik und Amerikanistik",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c3873d",
                                "name": "Institut für Elektrotechnik und Informationstechnik",
                                "secondary_names": [
                                    "Department of Electrical Engineering and Information Technology"
                                ],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c3879f",
                                "name": "Institut für Germanistik und vergleichende Literaturwissenschaft",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38796",
                                "name": "Institut für Humanwissenschaften",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38753",
                                "name": "Institut für Informatik",
                                "secondary_names": ["EIM-I"],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c3874d",
                                "name": "Institut für Mathematik",
                                "secondary_names": [
                                    "EIM-M",
                                    "Institute of Mathematics",
                                ],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38750",
                                "name": "Kunststofftechnik Paderborn",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38748",
                                "name": "Paderborn Center for Parallel Computing",
                                "secondary_names": ["PC2"],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38770",
                                "name": "Software Innovation Lab",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                            {
                                "_id": "6734a385088ed7cad3c38781",
                                "name": "UPB Racing Team",
                                "secondary_names": [],
                                "organization_id": "6734a385088ed7cad3c386f7",
                            },
                        ],
                    },
                    {
                        "organization": {
                            "_id": "6734a385088ed7cad3c38719",
                            "name": "Universität Potsdam",
                            "secondary_names": ["Potsdam University"],
                            "location": {
                                "_id": None,
                                "files": {},
                                "file_tags": {},
                                "country": "DE",
                                "state": "BB",
                                "postal_code": "14469",
                                "city": "Potsdam",
                                "street": "Am Neuen Palais 10",
                            },
                        },
                        "institutes": [
                            {
                                "_id": "6734a385088ed7cad3c3877e",
                                "name": "Institut für Chemie",
                                "secondary_names": ["Institute of Chemistry"],
                                "organization_id": "6734a385088ed7cad3c38719",
                            }
                        ],
                    },
                ]
            },
        )

        get_doc_organization = EndpointDocumentation(
            "organization",
            "Get a single organization by organization_id",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "organization_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        get_doc_organization.add_response(
            200,
            "Organization was retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "organization",
                    EndpointDocumentationPropertyType.OBJECT,
                    EndpointDocumentationPropertyType.NULL,
                    properties=[
                        Organization.openapi_documentation_property(),
                    ],
                )
            ],
            {
                "organization": {
                    "_id": "6734a385088ed7cad3c386f7",
                    "name": "Universität Paderborn",
                    "secondary_names": ["UPB", "Paderborn University"],
                    "location": {
                        "_id": None,
                        "files": {},
                        "file_tags": {},
                        "country": "DE",
                        "state": "NW",
                        "postal_code": "33098",
                        "city": "Paderborn",
                        "street": "Warburger Straße 100",
                    },
                }
            },
        )

        get_doc_organizations = EndpointDocumentation(
            "organizations",
            "Get multiple organizations by comma-separated organization_id values",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "organization_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        get_doc_organizations.add_response(
            200,
            "Organizations were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "organizations",
                    EndpointDocumentationPropertyType.ARRAY,
                    EndpointDocumentationPropertyType.NULL,
                    items=Organization.openapi_documentation_property(),
                )
            ],
            {
                "organizations": [
                    {
                        "_id": "6734a385088ed7cad3c386f7",
                        "name": "Universität Paderborn",
                        "secondary_names": ["UPB", "Paderborn University"],
                        "location": {
                            "_id": None,
                            "files": {},
                            "file_tags": {},
                            "country": "DE",
                            "state": "NW",
                            "postal_code": "33098",
                            "city": "Paderborn",
                            "street": "Warburger Straße 100",
                        },
                    },
                    {
                        "_id": "6734a385088ed7cad3c38719",
                        "name": "Universität Potsdam",
                        "secondary_names": ["Potsdam University"],
                        "location": {
                            "_id": None,
                            "files": {},
                            "file_tags": {},
                            "country": "DE",
                            "state": "BB",
                            "postal_code": "14469",
                            "city": "Potsdam",
                            "street": "Am Neuen Palais 10",
                        },
                    },
                ]
            },
        )

        get_doc_affiliations = EndpointDocumentation(
            "affiliations",
            "Get institutes and their organizations by comma-separated affiliation_id values",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "affiliation_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        get_doc_affiliations.add_response(
            200,
            "Institutes and organizations were retrieved successfully",
            [
                EndpointDocumentationProperty(
                    "affiliations",
                    EndpointDocumentationPropertyType.NULL,
                ),
                EndpointDocumentationProperty(
                    "institutes",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Institute.openapi_documentation_property(),
                ),
                EndpointDocumentationProperty(
                    "organizations",
                    EndpointDocumentationPropertyType.ARRAY,
                    items=Organization.openapi_documentation_property(),
                ),
            ],
            {
                "institutes": [
                    {
                        "_id": "6734a385088ed7cad3c38748",
                        "name": "Paderborn Center for Parallel Computing",
                        "secondary_names": ["PC2"],
                        "organization_id": "6734a385088ed7cad3c386f7",
                    }
                ],
                "organizations": [
                    {
                        "_id": "6734a385088ed7cad3c386f7",
                        "name": "Universität Paderborn",
                        "secondary_names": ["UPB", "Paderborn University"],
                        "location": {
                            "_id": None,
                            "files": {},
                            "file_tags": {},
                            "country": "DE",
                            "state": "NW",
                            "postal_code": "33098",
                            "city": "Paderborn",
                            "street": "Warburger Straße 100",
                        },
                    }
                ],
            },
        )

        post_doc_institute = EndpointDocumentation(
            "institute",
            "Add or edit an institute",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "ins_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "name",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "secondary_names",
                        EndpointDocumentationPropertyType.ARRAY,
                        EndpointDocumentationPropertyType.NULL,
                        items=EndpointDocumentationProperty(
                            "items", EndpointDocumentationPropertyType.STRING
                        ),
                    ),
                    EndpointDocumentationProperty(
                        "org_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        post_doc_institute.add_response(
            200,
            "Institute was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_doc_institute_merge = EndpointDocumentation(
            "institute-merge",
            "Merge two institutes",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "ins_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "merge_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        post_doc_institute_merge.add_response(
            200,
            "Institutes were merged successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        post_doc_organization = EndpointDocumentation(
            "organization",
            "Add or edit an organization",
            EndpointDocumentationProperty(
                "object",
                EndpointDocumentationPropertyType.OBJECT,
                properties=[
                    EndpointDocumentationProperty(
                        "org_id",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "name",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "secondary_names",
                        EndpointDocumentationPropertyType.ARRAY,
                        EndpointDocumentationPropertyType.NULL,
                        items=EndpointDocumentationProperty(
                            "items", EndpointDocumentationPropertyType.STRING
                        ),
                    ),
                    EndpointDocumentationProperty(
                        "location_street",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "location_city",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "location_postal_code",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "location_state",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                    EndpointDocumentationProperty(
                        "location_country",
                        EndpointDocumentationPropertyType.STRING,
                        EndpointDocumentationPropertyType.NULL,
                    ),
                ],
            ),
        )
        post_doc_organization.add_response(
            200,
            "Organization was created or updated successfully",
            [
                EndpointDocumentationProperty(
                    "result", EndpointDocumentationPropertyType.BOOLEAN
                )
            ],
            {"result": True},
        )

        AffiliationManager.add_get_documentation(get_doc)
        AffiliationManager.add_get_documentation(get_doc_organization)
        AffiliationManager.add_get_documentation(get_doc_organizations)
        AffiliationManager.add_get_documentation(get_doc_affiliations)
        AffiliationManager.add_post_documentation(post_doc_institute)
        AffiliationManager.add_post_documentation(
            post_doc_institute_merge,
            "Merges ins_id into merge_id. The merge move all projects and second_names for ins_id into merge_id. After the merge ins_id will be deleted.",
        )
        AffiliationManager.add_post_documentation(post_doc_organization)

    @classmethod
    def handle_get(
        cls,
        path: str,
        organization_id: str | None = None,
        affiliation_id: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        if path == "all":
            db_manager = DatabaseManager()
            all_orgs = db_manager.get_items(Organization)
            if all_orgs is None:
                return {"items": []}
            all_orgs = sorted(all_orgs, key=lambda x: x.name)
            all_affiliations = []
            for org in all_orgs:
                institutes = db_manager.get_items(
                    Institute, {"organization_id": str(org.db_id)}
                )
                if institutes is None:
                    institutes = []
                institutes = sorted(institutes, key=lambda x: x.name)
                institute_dicts = []
                for institute in institutes:
                    institute_dict = institute.db_repr()
                    institute_dict["_id"] = str(institute.db_id)
                    del institute_dict["files"]
                    del institute_dict["file_tags"]
                    institute_dicts.append(institute_dict)

                org_dict = org.db_repr()
                org_dict["_id"] = str(org.db_id)
                del org_dict["files"]
                del org_dict["file_tags"]
                all_affiliations.append(
                    {"organization": org_dict, "institutes": institute_dicts}
                )
            return {"affiliations": all_affiliations}

        if path == "organization":
            if organization_id is None:
                return {"organization": None}
            db_manager = DatabaseManager()
            organization = db_manager.get_item(Organization, oid=organization_id)
            if organization is None:
                return {"organization": None}
            return {"organization": organization.json_repr()}

        if path == "organizations":
            if organization_id is None:
                return {"organizations": None}
            db_manager = DatabaseManager()
            all_organizations = []
            for item in organization_id.split(","):
                organization = db_manager.get_item(Organization, oid=item.strip())
                if organization is not None:
                    all_organizations.append(organization.json_repr())
            return {"organizations": all_organizations}

        if path == "affiliations":
            if affiliation_id is None:
                return {"affiliations": None}
            db_manager = DatabaseManager()
            all_institutes = []
            all_organizations = []
            for item in affiliation_id.split(","):
                affiliation = db_manager.get_item(Institute, oid=item.strip())
                if affiliation is not None:
                    all_institutes.append(affiliation.json_repr())
                    organization = db_manager.get_item(
                        Organization, oid=affiliation.organization_id
                    )
                    if organization is not None:
                        all_organizations.append(organization.json_repr())
            return {"institutes": all_institutes, "organizations": all_organizations}

        return {"items": []}

    @classmethod
    def handle_post(
        cls,
        path: str,
        org_id: str | None = None,
        ins_id: str | None = None,
        name: str | None = None,
        secondary_names: list[str] | None = None,
        location_street: str | None = None,
        location_postal_code: str | None = None,
        location_city: str | None = None,
        location_state: str | None = None,
        location_country: str | None = None,
        merge_id: str | None = None,
        **kwargs,
    ) -> dict[str, Any]:
        # pylint: disable=R0911,R0912,R0913,R0914,R0915,R0917
        if path == "institute":
            db_manager = DatabaseManager()
            if ins_id is not None:
                institute_merge_source = db_manager.get_item(Institute, oid=ins_id)
                if institute_merge_source is None:
                    return {"result": False}
                if name is not None:
                    institute_merge_source.name = name
                if secondary_names is not None:
                    institute_merge_source.secondary_names = secondary_names
                if org_id is not None:
                    institute_merge_source.organization_id = org_id
                institute_merge_target_oid = db_manager.add_item(institute_merge_source)
                if institute_merge_target_oid is not None:
                    return {"result": True}
            if ins_id is None and name is not None and org_id is not None:
                institute_merge_source = Institute(
                    name=name,
                    secondary_names=(
                        secondary_names if secondary_names is not None else []
                    ),
                    organization_id=org_id,
                )
                institute_merge_target_oid = db_manager.add_item(institute_merge_source)
                if institute_merge_target_oid is not None:
                    return {"result": True}
            return {"result": False}
        if path == "institute-merge":
            db_manager = DatabaseManager()

            if ins_id is None or merge_id is None:
                return {"result": False}

            # an institute can not be merged into itself!
            if ins_id == merge_id:
                return {"result": False}

            # institute_merge_source will be merged into institute_merge_target
            # after the merge institute_merge_source will be deleted
            institute_merge_source = db_manager.get_item(Institute, oid=ins_id)
            institute_merge_target = db_manager.get_item(Institute, oid=merge_id)

            if institute_merge_source is None or institute_merge_target is None:
                return {"result": False}

            # add all names of institute_merge_source to institute_merge_target as secondary_names
            for n in institute_merge_source.secondary_names + [
                institute_merge_source.name
            ]:
                if n not in institute_merge_target.secondary_names:
                    institute_merge_target.secondary_names.append(n)

            institute_merge_target_oid = db_manager.add_item(institute_merge_target)
            if institute_merge_target_oid is None:
                return {"result": False}

            # move all projects of institute_merge_source to institute_merge_target
            projects = db_manager.get_items(Project, {"affiliation_id": ins_id})
            if projects is not None:
                for project in projects:
                    project.affiliation_id = str(institute_merge_target_oid)
                    pid = db_manager.add_item(project)
                    if pid is None:
                        return {"result": False}

            # change affiliation of all persons from institute_merge_source to institute_merge_target
            persons = db_manager.get_items(Person, {"affiliation_oid": ins_id})
            if persons is not None:
                for person in persons:
                    person.affiliation_oid = str(institute_merge_target_oid)
                    pid = db_manager.add_item(person)
                    if pid is None:
                        return {"result": False}

            # delete institute_merge_source after merge
            if db_manager.delete_item(institute_merge_source):
                return {"result": True}

            return {"result": False}
        if path == "organization":
            db_manager = DatabaseManager()
            if org_id is not None:
                org = db_manager.get_item(Organization, org_id)
                if org is None:
                    return {"result": False}
                if name is not None:
                    org.name = name
                if secondary_names is not None:
                    org.secondary_names = secondary_names
                if location_street is not None:
                    org.location.street = location_street
                if location_postal_code is not None:
                    org.location.postal_code = location_postal_code
                if location_city is not None:
                    org.location.city = location_city
                if location_state is not None:
                    org.location.state = location_state
                if location_country is not None:
                    org.location.country = Country[location_country]
                institute_merge_target_oid = db_manager.add_item(org)
                if institute_merge_target_oid is not None:
                    return {"result": True}
            if org_id is None and name is not None and location_country is not None:
                location = Location(
                    street=location_street,
                    postal_code=location_postal_code,
                    city=location_city,
                    state=location_state,
                    country=Country[location_country],
                )
                org = Organization(
                    name=name,
                    secondary_names=(
                        secondary_names if secondary_names is not None else []
                    ),
                    location=location,
                )
                institute_merge_target_oid = db_manager.add_item(org)
                if institute_merge_target_oid is not None:
                    return {"result": True}
            return {"result": False}
        return {"result": False}
