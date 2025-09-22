from perseus.datamanager import Project
from perseus.security import CoreRoleName

from ..BaseState import BaseState
from ..Task import Task
from perseus.frontend_form import TextBlock, RadioInput


class InitialState(BaseState):
    @classmethod
    def initialize(cls):
        InitialState.add_permission(CoreRoleName.OWNER)
        InitialState.add_frontend_menu_item("Initial State", "PlayCircleFilled")

    @classmethod
    def get_task_ids(cls) -> list[str]:
        return ["INITIAL_TASK"]

    @classmethod
    def get_tasks(
        cls, include_form: bool = True, project_id: str | None = None, **kwargs
    ) -> list[Task]:
        tasks = []
        for project in InitialState.get_state_projects():
            if project_id is not None and str(project.db_id) != project_id:
                continue

            task_id = "INITIAL_TASK"
            form = None
            if include_form:
                form = InitialState.get_basic_form(project, task_id)
                form.add_items(
                    TextBlock(
                        "This is the initial state of your project. <b>Please review it carefully!</b>"
                    ),
                    RadioInput(
                        "decision",
                        ("Yes", "Y"),
                        ("No", "N"),
                        label="Is this project correct?",
                    ),
                    TextBlock(
                        "When you check the project and answer 'Yes' it will be moved to running state."
                    ),
                )

            tasks.append(
                Task(
                    id=task_id,
                    title=f"Initial Task for {project.title}",
                    project_id=str(project.db_id),
                    project_type=project.project_type,
                    assignee=InitialState.task_assignee(project, task_id),
                    form=form,
                )
            )
        return tasks

    @classmethod
    def handle_action(cls, project: Project, task_id: str, content: dict):
        if task_id == "INITIAL_TASK" and "decision" in content:
            InitialState.trigger_event(
                project=project,
                value=content["decision"],
                comment=f"The project was checked with the decision {content['decision']}.",
                by=InitialState.task_assignee(project, task_id),
            )
