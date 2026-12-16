from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from gridfs.errors import NoFile

from perseus.datamanager import DatabaseManager, Project, ScientificField
from perseus.model.andromeda.project_overview import (
    PublicProjectInformationResponse,
    PublicProjectOverviewFiltersResponse,
    PublicProjectOverviewListResponse,
    PublicProjectOverviewResponse,
    PublicProjectScientificFieldResponse,
    SearchModel,
)
from perseus.services.file import DatabaseFileManager, FileManager
from perseus.services.project.image import DatabaseImageProvider, ImageProvider
from perseus.services.project.organization import (
    DatabaseOrganizationNameProvider,
    OrganizationNameProvider,
)
from perseus.services.project.pi import (
    DatabasePrincipalInvestigatorNameProvider,
    PrincipalInvestigatorNameProvider,
)
from perseus.services.project.public import (
    DatabasePublicProjectManager,
    PublicProjectManager,
)

router: APIRouter = APIRouter(
    tags=["Andromeda - Public Projects"], prefix="/project-overview"
)

MAX_PAGE_SIZE = 30


def get_manager() -> PublicProjectManager:
    return DatabasePublicProjectManager()


def get_db_manager() -> DatabaseManager:
    return DatabaseManager()


def get_file_manager() -> FileManager:
    return DatabaseFileManager()


def get_image_provider() -> ImageProvider:
    return DatabaseImageProvider()


def get_principal_investigator_name_provider() -> PrincipalInvestigatorNameProvider:
    return DatabasePrincipalInvestigatorNameProvider()


def get_organization_name_provider() -> OrganizationNameProvider:
    return DatabaseOrganizationNameProvider()


def _project_response(
    project: Project,
    request: Request,
    image_provider: ImageProvider,
    principal_investigator_name_provider: PrincipalInvestigatorNameProvider,
    organization_name_provider: OrganizationNameProvider,
) -> PublicProjectOverviewResponse:
    return PublicProjectOverviewResponse(
        project_oid=str(project.db_id),
        start=project.start,
        end=project.end,
        project_type=project.project_type,
        scientific_fields=[
            PublicProjectScientificFieldResponse(
                version=scientific_field.version,
                subject_id=scientific_field.subject_id,
                name=scientific_field.name,
                research_area=scientific_field.research_area,
                scientific_discipline=scientific_field.scientific_discipline,
            )
            for scientific_field in project.scientific_fields
        ],
        public_information=PublicProjectInformationResponse(
            title=project.public_information.title,
            description=project.public_information.description,
            links=project.public_information.links,
        ),
        principal_investigator=principal_investigator_name_provider.get_name(project),
        affiliation=organization_name_provider.get_name(project),
        public_image_url=(
            str(
                request.app.url_path_for(
                    "get_public_image", project_oid=str(project.db_id)
                )
            ).removeprefix("/")
            if image_provider.get_main_file_id(project) is not None
            else None
        ),
    )


@router.get(
    "/filters",
    response_model=PublicProjectOverviewFiltersResponse,
    summary="Fetch available public project overview filters",
)
def get_project_overview_filters(
    db_manager: Annotated[DatabaseManager, Depends(get_db_manager)],
) -> PublicProjectOverviewFiltersResponse:
    projects = (
        db_manager.get_items(
            Project, search_filter={"$and": [{"public_information.approval": True}]}
        )
        or []
    )
    project_types = sorted(
        {project.project_type for project in projects if project.project_type}
    )

    scientific_fields_by_key: dict[tuple[str, str], ScientificField] = {
        (field.version, field.subject_id): field
        for project in projects
        for field in project.scientific_fields
        if field.name is not None
    }
    scientific_fields = [
        scientific_fields_by_key[key] for key in sorted(scientific_fields_by_key)
    ]

    return PublicProjectOverviewFiltersResponse(
        project_types=project_types,
        scientific_fields=[
            PublicProjectScientificFieldResponse(
                version=scientific_field.version,
                subject_id=scientific_field.subject_id,
                name=scientific_field.name,
                research_area=scientific_field.research_area,
                scientific_discipline=scientific_field.scientific_discipline,
            )
            for scientific_field in scientific_fields
        ],
    )


@router.get(
    "",
    response_model=PublicProjectOverviewListResponse,
    summary="Fetch public running project overviews",
)
def get_project_overview(
    request: Request,
    manager: Annotated[PublicProjectManager, Depends(get_manager)],
    principal_investigator_name_provider: Annotated[
        PrincipalInvestigatorNameProvider,
        Depends(get_principal_investigator_name_provider),
    ],
    image_provider: Annotated[
        ImageProvider,
        Depends(get_image_provider),
    ],
    organization_name_provider: Annotated[
        OrganizationNameProvider,
        Depends(get_organization_name_provider),
    ],
    search_model: Annotated[SearchModel, Query()],
) -> PublicProjectOverviewListResponse:
    if (
        search_model.page < 1
        or search_model.page_size < 1
        or search_model.page_size > MAX_PAGE_SIZE
    ):
        raise HTTPException(status_code=400, detail="Invalid pagination parameters")

    projects, count = manager.find_by(
        page=search_model.page,
        limit=search_model.page_size,
        search=search_model.search,
        project_types=search_model.project_types,
        scientific_fields=search_model.scientific_fields,
    )

    return PublicProjectOverviewListResponse(
        items=[
            _project_response(
                project,
                request,
                image_provider,
                principal_investigator_name_provider,
                organization_name_provider,
            )
            for project in projects
        ],
        count=count,
    )


@router.get(
    "/{project_oid}",
    response_model=PublicProjectOverviewResponse,
    summary="Fetch one public running project overview",
)
def get_project(
    request: Request,
    project_oid: str,
    manager: Annotated[PublicProjectManager, Depends(get_manager)],
    principal_investigator_name_provider: Annotated[
        PrincipalInvestigatorNameProvider,
        Depends(get_principal_investigator_name_provider),
    ],
    image_provider: Annotated[
        ImageProvider,
        Depends(get_image_provider),
    ],
    organization_name_provider: Annotated[
        OrganizationNameProvider,
        Depends(get_organization_name_provider),
    ],
) -> PublicProjectOverviewResponse:
    project = manager.find(project_oid)

    if project is None:
        raise HTTPException(status_code=404, detail="Public project not found")

    return _project_response(
        project,
        request,
        image_provider,
        principal_investigator_name_provider,
        organization_name_provider,
    )


@router.get(
    "/{project_oid}/public-image",
    response_class=Response,
    summary="Fetch the public image for one public running project",
)
def get_public_image(
    project_oid: str,
    manager: Annotated[PublicProjectManager, Depends(get_manager)],
    image_provider: Annotated[
        ImageProvider,
        Depends(get_image_provider),
    ],
    file_manager: Annotated[FileManager, Depends(get_file_manager)],
) -> Response:
    try:
        project = manager.find(project_oid)
    except Exception as exception:
        raise HTTPException(
            status_code=500, detail="Could not fetch public project image"
        ) from exception

    if project is None:
        raise HTTPException(status_code=404, detail="Public image not found")

    file_id = image_provider.get_main_file_id(project)
    if file_id is None:
        raise HTTPException(status_code=404, detail="Public image not found")

    try:
        file = file_manager.get_file(file_id)
    except NoFile as exception:
        raise HTTPException(
            status_code=404, detail="Public image not found"
        ) from exception

    return Response(
        content=file.read(),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": (
                f'inline; filename="{quote(getattr(file, "filename", "public-image"))}"'
            ),
        },
    )
