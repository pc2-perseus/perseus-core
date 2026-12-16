import re
from datetime import datetime
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, HTTPException, Query

from perseus.documentation.DeprecatedAPIRoute import (
    DeprecatedAPIRoute,
    deprecated_endpoint,
)
from perseus.documentation.EndpointDeprecationRegistry import EndpointDeprecation

from perseus.container import Container
from perseus.datamanager import (
    DatabaseItem,
    DatabaseManager,
    FrontendMenuItem,
    LimitValue,
    Project,
    ResourceValue,
    Role,
)
from perseus.model.project_search import (
    ProjectSearchCheckResponse,
    ProjectSearchComputeProjectResponse,
    ProjectSearchDataDeletionPeriodResponse,
    ProjectSearchFilterOptionResponse,
    ProjectSearchFilterResponse,
    ProjectSearchFiltersResponse,
    ProjectSearchFundingResponse,
    ProjectSearchItemResponse,
    ProjectSearchLimitOverwriteResponse,
    ProjectSearchLimitResponse,
    ProjectSearchProjectResponse,
    ProjectSearchPublicInformationResponse,
    ProjectSearchPublicationDetailsResponse,
    ProjectSearchPublicationResponse,
    ProjectSearchQueryParams,
    ProjectSearchRequest,
    ProjectSearchResourceOverwriteResponse,
    ProjectSearchResourceResponse,
    ProjectSearchResponse,
    ProjectSearchScientificFieldResponse,
    ProjectSearchSourceResponse,
    ProjectSearchStateEventResponse,
    ProjectSearchStateMachineResponse,
)
from perseus.security import CoreRoleName
from perseus.services.project_search import ProjectSearchManager
from perseus.services.project_search.filters import initialize_search_filters

router = APIRouter(
    prefix="/service/ProjectSearch",
    tags=["Project Search"],
    route_class=DeprecatedAPIRoute,
)

SERVICE_NAME = "ProjectSearch"
SERVICE_PERMISSION_PATH = f"/service/{SERVICE_NAME}/*"
SERVICE_ROLES = (
    CoreRoleName.OWNER,
    CoreRoleName.FORMAL_REVIEWER,
    CoreRoleName.TECHNICAL_REVIEWER,
    CoreRoleName.REVIEW_MANAGER,
    CoreRoleName.SUPPORT_L1,
    CoreRoleName.SUPPORT_L2,
    CoreRoleName.SUPPORT_L3,
    CoreRoleName.SCIENTIFIC_SUPPORT,
    CoreRoleName.CLUSTER_ADMIN,
    CoreRoleName.PRIVACY_MANAGER,
)


@inject
def initialize_permissions(
    db_manager: DatabaseManager = Provide[Container.db_manager],
):
    roles = (
        db_manager.get_items(
            Role,
            search_filter={"name": {"$in": [role.value for role in SERVICE_ROLES]}},
        )
        or []
    )
    for role in roles:
        for method in ("GET", "POST", "DELETE"):
            role.add_permission(method, SERVICE_PERMISSION_PATH)
        role.add_permission("GET", "/file/*")
        role.add_permission("POST", "/file/project/*")
    if roles:
        db_manager.update_items(Role, roles)

    menu_item = db_manager.get_item(
        FrontendMenuItem, search_filter={"id": SERVICE_NAME}
    )
    if menu_item is None:
        menu_item = FrontendMenuItem(id=SERVICE_NAME, name="Project Search")
    menu_item.name = "Project Search"
    menu_item.icon = "FindInPage"
    menu_item.keyword = "service"
    menu_item.required_permissions.clear()
    for method in ("GET", "POST", "DELETE"):
        menu_item.add_required_permission(method, SERVICE_PERMISSION_PATH)
    db_manager.add_item(menu_item)

    initialize_search_filters(db_manager)


def _files_response(item: DatabaseItem) -> dict[str, str]:
    return {name: str(oid) for name, oid in item.files.items()}


def _nested_oid(item: DatabaseItem) -> str | None:
    # Nested records retain null IDs; projects and scientific fields stringify IDs.
    return str(item.db_id) if item.db_id is not None else None


def _resource_response(resource: ResourceValue) -> ProjectSearchResourceResponse:
    return ProjectSearchResourceResponse(
        _id=_nested_oid(resource),
        files=_files_response(resource),
        file_tags=resource.file_tags,
        resource_id=resource.resource_id,
        value=resource.value,
        start=resource.start.isoformat(),
        end=resource.end.isoformat(),
        compute_project_id=resource.compute_project_id,
        partitions=resource.partitions,
        overwrites=[
            ProjectSearchResourceOverwriteResponse(
                _id=_nested_oid(overwrite),
                files=_files_response(overwrite),
                file_tags=overwrite.file_tags,
                overwrite_id=overwrite.overwrite_id,
                type=overwrite.type.name,
                start=overwrite.start.isoformat(),
                end=overwrite.end.isoformat(),
                value=overwrite.value,
                comment=overwrite.comment,
            )
            for overwrite in resource.overwrites
        ],
        priority=resource.priority,
        blocked=resource.blocked,
    )


def _limit_response(limit: LimitValue) -> ProjectSearchLimitResponse:
    return ProjectSearchLimitResponse(
        _id=_nested_oid(limit),
        files=_files_response(limit),
        file_tags=limit.file_tags,
        limit_id=limit.limit_id,
        value=limit.value,
        start=limit.start.isoformat(),
        end=limit.end.isoformat(),
        affected_users=limit.affected_users,
        compute_project_id=limit.compute_project_id,
        overwrites=[
            ProjectSearchLimitOverwriteResponse(
                _id=_nested_oid(overwrite),
                files=_files_response(overwrite),
                file_tags=overwrite.file_tags,
                overwrite_id=overwrite.overwrite_id,
                type=overwrite.type.name,
                start=overwrite.start.isoformat(),
                end=overwrite.end.isoformat(),
                value=overwrite.value,
                comment=overwrite.comment,
            )
            for overwrite in limit.overwrites
        ],
    )


def _project_response(project: Project) -> ProjectSearchItemResponse:
    source = project.source
    public_information = project.public_information
    return ProjectSearchItemResponse(
        _id=str(project.db_id),
        files=_files_response(project),
        file_tags=project.file_tags,
        abbreviation=project.abbreviation,
        title=project.title,
        description=project.description,
        project_type=project.project_type,
        call=project.call,
        source=(
            ProjectSearchSourceResponse(
                _id=_nested_oid(source),
                files=_files_response(source),
                file_tags=source.file_tags,
                name=source.name,
                foreign_id=source.foreign_id,
                created=source.created.isoformat(),
                is_followup=source.is_followup,
                predecessor_id=source.predecessor_id,
                raw=source.raw,
            )
            if source is not None
            else None
        ),
        affiliation_id=project.affiliation_id,
        principal_investigator_id=project.principal_investigator_id,
        person_of_contact_id=project.person_of_contact_id,
        member_ids=project.member_ids,
        scientific_fields=[
            ProjectSearchScientificFieldResponse(
                _id=str(field.db_id),
                files=_files_response(field),
                file_tags=field.file_tags,
                version=field.version,
                subject_id=field.subject_id,
                name=field.name,
                research_area=field.research_area,
                scientific_discipline=field.scientific_discipline,
            )
            for field in project.scientific_fields
        ],
        start=project.start.isoformat() if project.start is not None else None,
        end=project.end.isoformat() if project.end is not None else None,
        requested_resources=[
            _resource_response(resource) for resource in project.requested_resources
        ],
        granted_resources=[
            _resource_response(resource) for resource in project.granted_resources
        ],
        requested_limits=[_limit_response(limit) for limit in project.requested_limits],
        granted_limits=[_limit_response(limit) for limit in project.granted_limits],
        compute_projects=[
            ProjectSearchComputeProjectResponse(
                _id=_nested_oid(compute_project),
                files=_files_response(compute_project),
                file_tags=compute_project.file_tags,
                compute_project_id=compute_project.compute_project_id,
                member_ids=compute_project.member_ids,
                custom_fields=compute_project.custom_fields,
            )
            for compute_project in project.compute_projects
        ],
        publications=[
            ProjectSearchPublicationResponse(
                _id=_nested_oid(publication),
                files=_files_response(publication),
                file_tags=publication.file_tags,
                type=publication.type,
                content=publication.content,
                details=[
                    ProjectSearchPublicationDetailsResponse(
                        _id=_nested_oid(detail),
                        files=_files_response(detail),
                        file_tags=detail.file_tags,
                        source=detail.source,
                        title=detail.title,
                        authors=detail.authors,
                        abstract=detail.abstract,
                        venue=detail.venue,
                        publisher=detail.publisher,
                        year=detail.year,
                        citation_count=detail.citation_count,
                        journal=detail.journal,
                        bibtex=detail.bibtex,
                        created=(
                            detail.created.isoformat()
                            if detail.created is not None
                            else None
                        ),
                    )
                    for detail in publication.details
                ],
            )
            for publication in project.publications
        ],
        data_deletion_periods=[
            ProjectSearchDataDeletionPeriodResponse(
                _id=_nested_oid(period),
                files=_files_response(period),
                file_tags=period.file_tags,
                state_id=period.state_id,
                key=period.key.value,
                additional_period=(
                    period.additional_period.total_seconds()
                    if period.additional_period is not None
                    else None
                ),
            )
            for period in project.data_deletion_periods
        ],
        funding=[
            ProjectSearchFundingResponse(
                _id=_nested_oid(funding),
                files=_files_response(funding),
                file_tags=funding.file_tags,
                agency=funding.agency,
                identifier=funding.identifier,
            )
            for funding in project.funding
        ],
        public_information=ProjectSearchPublicInformationResponse(
            _id=_nested_oid(public_information),
            files=_files_response(public_information),
            file_tags=public_information.file_tags,
            approval=public_information.approval,
            rejection_reason=public_information.rejection_reason,
            title=public_information.title,
            description=public_information.description,
            links=public_information.links,
        ),
        state_machine=ProjectSearchStateMachineResponse(
            current_states=project.state_machine.current_states(),
            events=[
                ProjectSearchStateEventResponse(
                    state_id=event.state_id,
                    value=event.value,
                    comment=event.comment,
                    by=event.by,
                    occurred=(
                        event.occurred.isoformat()
                        if isinstance(event.occurred, datetime)
                        else event.occurred
                    ),
                    state_overwrite=event.state_overwrite,
                )
                for event in project.state_machine.events
            ],
            graph=project.state_machine.to_mermaid(),
        ),
        custom_fields=project.custom_fields,
        is_active=project.is_active,
    )


def search_response(
    manager: ProjectSearchManager,
    search: str | None,
    filters: dict[str, list[str | int | float | bool]],
    page: int | None,
    size: int | None,
) -> ProjectSearchResponse:
    try:
        projects = manager.search(search, filters, page, size)
    except re.error as exception:
        raise HTTPException(
            status_code=400, detail="Invalid search regular expression"
        ) from exception
    return ProjectSearchResponse(
        projects=[_project_response(project) for project in projects],
        count=len(projects),
    )


@router.get(
    "/filters",
    response_model=ProjectSearchFiltersResponse,
    summary="Get available project search filters",
)
@inject
def get_filters(
    manager: Annotated[
        ProjectSearchManager, Depends(Provide[Container.project_search_manager])
    ],
) -> ProjectSearchFiltersResponse:
    return ProjectSearchFiltersResponse(
        filters=[
            ProjectSearchFilterResponse(
                _id=str(item.db_id),
                files=_files_response(item),
                file_tags=item.file_tags,
                filter_id=item.filter_id,
                name=item.name,
                options=[
                    ProjectSearchFilterOptionResponse(
                        label=option["label"], value=option["value"]
                    )
                    for option in item.options
                ],
            )
            for item in manager.get_filters()
        ]
    )


@router.get(
    "/search",
    response_model=ProjectSearchResponse,
    summary="Search projects with repeatable query filters",
    responses={400: {"description": "Invalid search regular expression"}},
)
@inject
def get_search(
    params: Annotated[ProjectSearchQueryParams, Query()],
    manager: Annotated[
        ProjectSearchManager, Depends(Provide[Container.project_search_manager])
    ],
) -> ProjectSearchResponse:
    filters = params.model_dump(exclude={"search", "page", "size"}, exclude_none=True)
    return search_response(
        manager, params.search, filters, max(params.page, 1), params.size
    )


@router.post(
    "/search",
    response_model=ProjectSearchResponse,
    summary="Search projects",
    responses={
        400: {
            "description": "Missing search/filters or invalid search regular expression"
        }
    },
)
@deprecated_endpoint(
    EndpointDeprecation(
        endpoint="/service/ProjectSearch/search",
        http_method="post",
        deprecation_date=datetime.strptime("05-11-2026", "%d-%m-%Y").date(),
        replacement="/service/ProjectSearch/search",
        removal_version="28.0.0",
        note=(
            "Use GET /service/ProjectSearch/search with filters as repeated "
            "query parameters. This endpoint will be removed in 28.0.0"
        ),
    )
)
@inject
def post_search(
    payload: ProjectSearchRequest,
    manager: Annotated[
        ProjectSearchManager, Depends(Provide[Container.project_search_manager])
    ],
    search: str | None = None,
    page: int | None = None,
    size: int | None = None,
) -> ProjectSearchResponse:
    """Search with optional pagination; body fields take precedence over query fields."""
    # The legacy service accepted parameters from both the query and JSON body.
    # Explicit nulls in the body must not turn into pagination defaults.

    if "search" in payload.model_fields_set:
        search = payload.search
    if "page" in payload.model_fields_set:
        page = payload.page
    if "size" in payload.model_fields_set:
        size = payload.size

    if search is None or payload.filters is None:
        raise HTTPException(
            status_code=400,
            detail="'search' and 'filters' are required",
        )

    return search_response(manager, search, payload.filters, page, size)


@router.get(
    "/check",
    response_model=ProjectSearchCheckResponse,
    summary="Check project search permissions",
)
def check() -> ProjectSearchCheckResponse:
    return ProjectSearchCheckResponse()


@router.get(
    "/{project_oid}",
    response_model=ProjectSearchProjectResponse,
    summary="Get a project or its followup/predecessor",
)
@inject
def get_project(
    project_oid: str,
    manager: Annotated[
        ProjectSearchManager, Depends(Provide[Container.project_search_manager])
    ],
    action: str | None = None,
) -> ProjectSearchProjectResponse:
    project = manager.get_project(project_oid, action)
    return ProjectSearchProjectResponse(
        project=_project_response(project) if project is not None else None
    )
