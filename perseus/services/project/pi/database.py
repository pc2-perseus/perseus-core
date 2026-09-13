from perseus.datamanager import DatabaseManager, Person, Project

from .base import PrincipalInvestigatorNameProvider


class DatabasePrincipalInvestigatorNameProvider(PrincipalInvestigatorNameProvider):
    def __init__(self, db_manager: DatabaseManager | None = None):
        self.db_manager = db_manager or DatabaseManager()

    def get_name(self, project: Project) -> str | None:
        if project.principal_investigator_id is None:
            return None

        person = self.db_manager.get_item(Person, oid=project.principal_investigator_id)
        if person is None:
            return None

        return person.full_name()
