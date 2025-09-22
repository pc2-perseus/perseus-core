from perseus.datamanager import Project, DatabaseManager
from perseus.security import CoreRoleName

from ..BaseState import BaseState
from ..Task import Task
from perseus.frontend_form import TextBlock, RadioInput, TextareaInput, DateInput
from perseus.state_machine import Event


class ComputeProjectRunning(BaseState):
    @classmethod
    def initialize(cls):
        ComputeProjectRunning.add_permission(CoreRoleName.OWNER)
        ComputeProjectRunning.add_frontend_menu_item(
            "Running projects", "DirectionsRun"
        )

    @classmethod
    def get_task_ids(cls) -> list[str]:
        return ["RUNNING_PROJECT"]

    @classmethod
    def get_tasks(
        cls, include_form: bool = True, project_id: str | None = None, **kwargs
    ) -> list[Task]:
        tasks = []
        for project in ComputeProjectRunning.get_state_projects():
            if project_id is not None and str(project.db_id) != project_id:
                continue

            task_id = "RUNNING_PROJECT"  # Use this task id to identify the submitted task in case there is more than one task per project

            # Create a form and add items to it
            form = None
            if include_form:
                form = ComputeProjectRunning.get_basic_form(project, task_id)
                form.add_items(
                    TextBlock(
                        "<h2>Archive project?</h2>Should we <i>archive</i> this project?"
                    ),
                    RadioInput(
                        "decision",
                        ("Yes", "Y"),
                        ("No", "N"),
                        label="Should we archive this project?",
                    ),
                    DateInput("date_of_decision", label="Date of decision"),
                    TextareaInput(
                        "description",
                        label="Description",
                        helper_text="Why should we archive this project?",
                    ),
                    TextBlock(
                        "When we archive the project the users can not access the compute resources anymore. <b>Handle with care!</b>"
                    ),
                )

            # Append task to list
            tasks.append(
                Task(
                    title=f"Check running project '{project.title}'",
                    id=task_id,
                    project_id=str(project.db_id),
                    project_type=project.project_type,
                    assignee=ComputeProjectRunning.task_assignee(project, task_id),
                    form=form,
                )
            )
        return tasks

    @classmethod
    def handle_action(cls, project: Project, task_id: str, content: dict):
        if task_id == "RUNNING_PROJECT" and "decision" in content:
            if content["decision"] == "Y":
                ComputeProjectRunning.trigger_event(
                    project=project,
                    value=content["decision"],
                    comment=f"The project was archive with the decision 'Yes'. The date of the decision was {content['date_of_decision']}. The description was: {content['description']}",
                    by=ComputeProjectRunning.task_assignee(project, task_id),
                )
            else:
                db_manager = DatabaseManager()
                project.state_machine.add_event(
                    Event(
                        "NOTE",
                        value="NOTE",
                        comment="Project was checked for ArchiveState. Decision was 'No'.",
                        by=ComputeProjectRunning.task_assignee(project, task_id),
                    )
                )
                db_manager.add_item(project)
