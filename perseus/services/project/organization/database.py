from perseus.datamanager import DatabaseManager, Institute, Organization, Project

from .base import OrganizationNameProvider


class DatabaseOrganizationNameProvider(OrganizationNameProvider):
    def __init__(self):
        self.db_manager = DatabaseManager()

    def get_name(self, project: Project) -> str | None:
        if project.affiliation_id is None:
            return None

        institute = self.db_manager.get_item(Institute, oid=project.affiliation_id)
        if institute is not None and institute.organization_id is not None:
            organization = self.db_manager.get_item(
                Organization, oid=institute.organization_id
            )
            if organization is not None:
                return organization.name

        organization = self.db_manager.get_item(
            Organization, oid=project.affiliation_id
        )
        if organization is not None:
            return organization.name

        return None
