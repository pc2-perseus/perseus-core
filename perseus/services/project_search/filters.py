import inspect
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from functools import partial

import perseus.states
from perseus.datamanager import (
    Cluster,
    DatabaseManager,
    Organization,
    Project,
    Resource,
    SearchFilter,
    dfg_classifications,
)
from perseus.utils import add_cronjob


def _text_options(
    values: Iterable[str | None], *, reverse: bool = False
) -> list[dict[str, str]]:
    return [
        {"label": value, "value": value}
        for value in sorted({value for value in values if value}, reverse=reverse)
    ]


def collect_search_filter(db_manager: DatabaseManager) -> None:
    """Refresh the stored filter choices from current project and reference data."""
    projects = db_manager.get_items(Project)
    organizations = db_manager.get_items(Organization)
    existing_filters = db_manager.get_items(SearchFilter)
    if projects is None or organizations is None or existing_filters is None:
        return

    recent_start = datetime.now(tz=timezone.utc) - timedelta(days=365)
    resource_ids = {
        resource.resource_id
        for project in projects
        if project.is_active
        or (
            project.source is not None
            and project.start is not None
            and project.start > recent_start
        )
        for resource in project.granted_resources
    }
    resource_options = []
    for resource_id in resource_ids:
        resource = db_manager.get_item(Resource, search_filter={"id": resource_id})
        if resource is None:
            continue
        cluster = db_manager.get_item(
            Cluster, search_filter={"id": resource.cluster_id}
        )
        if cluster is not None:
            resource_options.append(
                {"label": f"{cluster.name} {resource.name}", "value": resource_id}
            )
    resource_options.sort(key=lambda option: option["label"])

    scientific_fields = {
        (field.version, field.subject_id)
        for project in projects
        for field in project.scientific_fields
        if field is not None
    }
    new_filters = [
        SearchFilter(
            filter_id="project_type",
            name="Project type",
            options=_text_options(project.project_type for project in projects),
        ),
        SearchFilter(
            filter_id="call",
            name="Call",
            options=_text_options((project.call for project in projects), reverse=True),
        ),
        SearchFilter(
            filter_id="source",
            name="Source",
            options=_text_options(
                project.source.name
                for project in projects
                if project.source is not None
            ),
        ),
        SearchFilter(
            filter_id="organization",
            name="Organization",
            options=sorted(
                [{"label": org.name, "value": str(org.db_id)} for org in organizations],
                key=lambda option: option["label"],
            ),
        ),
        SearchFilter(
            filter_id="followup",
            name="Followup proposal",
            options=[{"label": "Yes", "value": True}, {"label": "No", "value": False}],
        ),
        SearchFilter(
            filter_id="state",
            name="Current state",
            options=_text_options(
                name
                for name, state in inspect.getmembers(perseus.states, inspect.isclass)
                if issubclass(state, perseus.states.BaseState)
                and name != perseus.states.BaseState.__name__
            ),
        ),
        SearchFilter(
            filter_id="is_active",
            name="Is active",
            options=[{"label": "Yes", "value": True}, {"label": "No", "value": False}],
        ),
        SearchFilter(
            filter_id="requested_resources",
            name="Requested resources",
            options=resource_options,
        ),
        SearchFilter(
            filter_id="granted_resources",
            name="Granted resources",
            options=resource_options,
        ),
        SearchFilter(
            filter_id="scientific_field",
            name="Scientific field",
            options=[
                {
                    "label": f"{version}/{subject_id} ({subject['name']})",
                    "value": f"{version}/{subject_id}",
                }
                for version, subjects in dfg_classifications.items()
                for subject_id, subject in subjects.items()
                if (version, subject_id) in scientific_fields
            ],
        ),
    ]

    existing_by_key = {(item.filter_id, item.name): item for item in existing_filters}
    for definition in new_filters:
        current = existing_by_key.pop((definition.filter_id, definition.name), None)
        if current is None:
            db_manager.add_item(definition)
        else:
            current.options = definition.options
            db_manager.add_item(current)
    for obsolete in existing_by_key.values():
        db_manager.delete_item(obsolete)


def initialize_search_filters(db_manager: DatabaseManager) -> None:
    refresh = partial(collect_search_filter, db_manager)
    refresh()
    add_cronjob(refresh, "* * * * *", name="collect_search_filter")
