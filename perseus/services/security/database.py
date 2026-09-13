from bson import ObjectId

from perseus.datamanager import Project, Person

from .base import AccessControl


class DatabaseAccessControl(AccessControl):
    def is_pi_pc(self, project: Project, person: str | ObjectId | Person) -> bool:
        if isinstance(person, str):
            person_oid = person
        elif isinstance(person, ObjectId):
            person_oid = str(person)
        elif isinstance(person, Person):
            person_oid = str(person.db_id)
        else:
            raise TypeError("Invalid person parameter provided")

        return person_oid in {
            project.principal_investigator_id,
            project.person_of_contact_id,
        }
