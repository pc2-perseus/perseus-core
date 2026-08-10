from bson import ObjectId
from fastapi import HTTPException

from perseus.datamanager import ComputeProject, DatabaseManager, Person, Project

from .base import UserManager


class DatabaseUserManager(UserManager):
    def __init__(self):
        self.db_manager = DatabaseManager()

    def find_by(self, project: Project) -> list[Person]:
        person_oids = {
            oid
            for oid in [
                project.principal_investigator_id,
                project.person_of_contact_id,
                *project.member_ids,
            ]
            if oid is not None
        }
        for compute_project in project.compute_projects:
            person_oids.update(compute_project.member_ids)

        person_oids = [ObjectId(i) for i in person_oids]

        return (
            self.db_manager.get_items(
                Person,
                search_filter={"_id": {"$in": person_oids}},
            )
            or []
        )

    def add(
        self,
        project: Project,
        compute_project: ComputeProject,
        person: Person,
        current_user: Person,
    ) -> None:
        compute_project.member_ids.append(str(person.db_id))

        self._save_project(project)

    def remove(
        self,
        project: Project,
        compute_project: ComputeProject,
        person: Person,
        current_user: Person,
    ) -> None:
        compute_project.member_ids.remove(str(person.db_id))

        self._save_project(project)

    def make_pc(self, project: Project, person: Person, current_user: Person) -> None:
        project.person_of_contact_id = str(person.db_id)

        self._save_project(project)

    def _save_project(self, project: Project) -> None:
        if self.db_manager.add_item(project) is None:
            raise HTTPException(status_code=500, detail="Could not update project")
