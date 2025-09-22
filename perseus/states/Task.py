from dataclasses import dataclass
from datetime import datetime

from perseus.frontend_form.FrontendForm import FrontendForm


@dataclass
class Task:
    """
    This class represents a task for a project in a certain state.

    :param id: The id of the task
    :type id: str
    :param title: The title of the task
    :type title: str
    :param project_id: The id of the related project
    :type project_id: str
    :param assignee: The username of the assignee if the task is assigned
    :type assignee: str | None
    :param form: The frontend form for the task
    :type form: FrontendForm
    :param project_type: The type of the project displayed in the frontend
    :type project_type: str | None
    :param created: When the task was created
    :type created: datetime
    :param due: When the task has to be done
    :type due: datetime
    """

    id: str
    title: str
    project_id: str
    assignee: str | None
    form: FrontendForm | None = None
    project_type: str | None = None
    created: datetime | None = None
    due: datetime | None = None

    def to_dict(self):
        # pylint: disable=C0116
        return {
            "id": self.id,
            "title": self.title,
            "project_id": self.project_id,
            "project_type": self.project_type,
            "assignee": self.assignee,
            "form": None if self.form is None else self.form.json_repr(),
            "created": self.created,
            "due": self.due,
        }
