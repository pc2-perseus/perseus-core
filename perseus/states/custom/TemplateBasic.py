"""
Use this template if you want to add a new basic state to PERSEUS.
If you want to use a push state (no functionality but just pushes a project forward) check out TemplatePush.py.
Please note that you have to add your new state to the __init__.py file in the custom states directory to enable it.
"""

from perseus.datamanager import Project
from perseus.security import CoreRoleName
from perseus.utils import add_cronjob
from perseus.frontend_form import TextBlock, RadioInput

from ..BaseState import BaseState
from ..Task import Task


class TemplateBasic(BaseState):  # Replace "TemplateBasic" with your custom state name
    @classmethod
    def initialize(cls):
        # You have to add permission for every role that should be able to work on this state, like
        TemplateBasic.add_permission(CoreRoleName.OWNER)

        # To display a menu item in the frontend, add the following line
        # (the second parameter sets the icon displayed on the menu item; check out the documentation for all options)
        TemplateBasic.add_frontend_menu_item("Menu Item Text", "Business")

        # You can also add cronjobs by creating a job
        def my_cronjob():
            pass  # add some functionality here

        # and adding the job to the system
        add_cronjob(my_cronjob, "* * * * *")

    @classmethod
    def get_tasks(cls, include_form: bool = True, **kwargs) -> list[Task]:
        tasks = []
        for project in TemplateBasic.get_state_projects():
            # Use this task id to identify the submitted task in case there is more than one task per project
            task_id = "MY_TASK_ID"

            # Create a form and add items to it
            form = TemplateBasic.get_basic_form(project, task_id)
            form.add_items(
                TextBlock(
                    "You can type **some** markup text <a href='some://link' target='_blank'>here</a>"
                ),
                RadioInput(
                    "decision",
                    ("Yes", "Y"),
                    ("No", "N"),
                    label="Decision",
                ),
            )  # Please check out the documentation on what items you can add to forms

            # Append task to list
            tasks.append(
                Task(
                    id=task_id,
                    title="Title of this task",
                    project_id=str(project.db_id),
                    assignee=TemplateBasic.task_assignee(project, task_id),
                    form=form,
                )
            )
        return tasks

    @classmethod
    def handle_action(cls, project: Project, task_id: str, content: dict):
        # "content" holds the data submitted with the task - you probably want to access this data to decide if you want
        # to trigger an event on the project's state machine and if so which one, for example
        if task_id == "MY_TASK_ID" and "decision" in content:
            TemplateBasic.trigger_event(
                project=project,
                value=content["decision"],
                comment=f"This comment will be visible in the event queue - the decision was {content["decision"]}",
                by=TemplateBasic.task_assignee(project, task_id),
            )
