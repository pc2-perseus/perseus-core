from abc import ABC, abstractmethod
from typing import Any
from datetime import datetime, timezone

from perseus.datamanager import (
    DatabaseManager,
    FrontendMenuItem,
    FrontendMenuItemIcon,
    Project,
    DataDeletionEntry,
    Role,
    PersistentStateStorage,
    TempStateStorage,
    EmailTemplate,
    Person,
    UserSettingValue,
    NotificationType,
    EmailTemplateType,
)
from perseus.frontend_form import FrontendForm
from perseus.security import CoreRoleName, ldap_data
from perseus.state_machine import Event, StateMachine, Path
from perseus.utils import add_cronjob
from perseus.logger import production_logger, development_logger
from perseus.config import LDAP_USER_FILTER

from .Task import Task


class BaseState(ABC):

    @classmethod
    @abstractmethod
    def initialize(cls):
        """
        Initializes the state.
        """

    @classmethod
    def get_task_ids(cls) -> list[str]:
        """
        Returns a list of all task ids currently active in this state.

        :return: A list of all tasks ids
        :rtype: list[str]
        """
        return []

    @classmethod
    @abstractmethod
    def get_tasks(cls, **kwargs) -> list[Task]:
        """
        Returns a list of all task currently active in this state.

        :return: A list of all tasks
        :rtype: list[Task]
        """

    @classmethod
    @abstractmethod
    def handle_action(cls, project: Project, task_id: str, content: dict):
        """
        Handles an action handed to this state.

        :param project: The project corresponding to this action
        :type project: Project
        :param task_id: The ID of the task that the action belongs to
        :type task_id: str
        :param content: The action's content
        :type content: dict
        """

    @classmethod
    def get_internal_state_machine(cls, project: Project | None = None) -> StateMachine:
        """
        Returns the internal state machine that is given to a project when it enters this state.

        :param project: The corresponding project
        :type project: Project
        :return: The internal state if available
        :rtype: StateMachine | None
        """
        # pylint: disable=W0613
        return StateMachine(Path(("PRETREATMENT", None), ("IN_STATE", None)))

    @classmethod
    def pretreatment(cls, project: Project) -> bool:
        """
        Executes a pretreatment action on a project before entering this state completely.

        :param project: The corresponding project
        :type project: Project
        """
        return True

    @classmethod
    def pretreatment_error(cls, project: Project):
        """
        Called when a pretreatment fails.

        :param project: The corresponding project
        :type project: Project
        """
        return

    @classmethod
    def send_internal_email_template(
        cls,
        project: Project,
        role: CoreRoleName,
        subject: str | None = None,
        template_id: str | None = None,
    ):
        if template_id is None:
            template_id = cls.__name__
        db_manager = DatabaseManager()
        email_template = db_manager.get_item(
            EmailTemplate,
            search_filter={
                "template_id": template_id,
                "email_template_type": EmailTemplateType.INTERNAL.value,
            },
        )
        if email_template is None:
            production_logger.error(
                "Email template not found, abort sending email in state %s for project %s",
                cls.__name__,
                str(project.db_id),
            )
            development_logger.error(
                "Email template not found, abort sending email in state %s for project %s",
                cls.__name__,
                str(project.db_id),
            )
            return

        email_addresses = set()
        all_user_settings = db_manager.get_items(UserSettingValue)
        if all_user_settings is None:
            production_logger.error(
                "Cannot fetch user settings, abort sending email in state ComputeProjectGranting for project %s",
                str(project.db_id),
            )
            development_logger.error(
                "Cannot fetch user settings, abort sending email in state ComputeProjectGranting for project %s",
                str(project.db_id),
            )
            return
        role_data = db_manager.get_item(Role, search_filter={"name": role.value})
        if role_data is None:
            production_logger.error(
                "Cannot find role %s, abort sending email in state ComputeProjectGranting for project %s",
                role,
                str(project.db_id),
            )
            development_logger.error(
                "Cannot find role %s, abort sending email in state ComputeProjectGranting for project %s",
                role,
                str(project.db_id),
            )
            return
        activated_notifications = []
        for user in map(
            lambda f: f.user,
            filter(
                lambda s: s.setting_id == "NOTIFICATIONS" and s.value, all_user_settings
            ),
        ):
            if user in role_data.users:
                activated_notifications.append(user)
                continue
            _search_filter = LDAP_USER_FILTER.replace("{username}", user)
            ldap_data_fetch = ldap_data(
                search_filter=_search_filter, return_user_data=True
            )
            if "groups" in ldap_data_fetch and any(
                g for g in role_data.groups if g in ldap_data_fetch["groups"]
            ):
                activated_notifications.append(user)

        for item in [
            s
            for s in all_user_settings
            if s.setting_id == f"NOTIFICATIONS_{NotificationType.EMAIL.value}"
            and s.user in activated_notifications
        ]:
            email_addresses.add(item.value)

        if len(email_addresses) == 0:
            production_logger.error(
                "Cannot find a contact email address, abort sending email in state ComputeProjectGranting for project %s",
                str(project.db_id),
            )
            development_logger.error(
                "Cannot find a contact email address, abort sending email in state ComputeProjectGranting for project %s",
                str(project.db_id),
            )
            return
        for email_address in email_addresses:
            email_template.format_email_template(project).send(
                email_address, subject if subject is not None else email_template.name
            )

    @classmethod
    def send_external_email_template(
        cls,
        project: Project,
        include_principal_investigator: bool = True,
        include_person_of_contact: bool = True,
        subject: str | None = None,
        template_id: str | None = None,
        template: EmailTemplate | None = None,
    ):
        db_manager = DatabaseManager()

        if template is not None:
            email_template = template
        else:
            if template_id is None:
                template_id = cls.__name__

            email_template = db_manager.get_item(
                EmailTemplate,
                search_filter={
                    "template_id": template_id,
                    "email_template_type": EmailTemplateType.EXTERNAL.value,
                },
            )
            if email_template is None:
                production_logger.error(
                    "Email template not found, abort sending email in state %s for project %s",
                    cls.__name__,
                    str(project.db_id),
                )
                development_logger.error(
                    "Email template not found, abort sending email in state %s for project %s",
                    cls.__name__,
                    str(project.db_id),
                )
                return

        # we are using a set so that an email address cannot be set twice
        email_addresses = set()

        if include_principal_investigator:
            principal_investigator = db_manager.get_item(
                Person, oid=project.principal_investigator_id
            )
            if principal_investigator is not None:
                email_addresses.add(principal_investigator.email)

        if include_person_of_contact:
            person_of_contact = db_manager.get_item(
                Person, oid=project.person_of_contact_id
            )
            if person_of_contact is not None:
                email_addresses.add(person_of_contact.email)

        if len(email_addresses) == 0:
            production_logger.error(
                "Cannot find a contact email address, abort sending email in state ComputeProjectGranting for project %s",
                str(project.db_id),
            )
            development_logger.error(
                "Cannot find a contact email address, abort sending email in state ComputeProjectGranting for project %s",
                str(project.db_id),
            )
            return
        for email_address in email_addresses:
            email_template.format_email_template(project).send(
                email_address, subject if subject is not None else email_template.name
            )

    @classmethod
    def enable_pretreatment(cls):
        def pretreatment_execution():
            db_manager = DatabaseManager()
            all_projects = cls.get_state_projects(exclude_pretreatment=False)
            for project in all_projects:
                if "PRETREATMENT" in cls.get_current_internal_states(project):
                    production_logger.info(
                        "Execute pretreatment for project %s in state %s",
                        str(project.db_id),
                        cls.__name__,
                    )
                    if cls.pretreatment(project):
                        project = db_manager.get_item(Project, oid=project.db_id)
                        cls.trigger_internal_event(project, Event("PRETREATMENT"))
                    else:
                        production_logger.error(
                            "Failed pretreatment for project %s in state %s",
                            str(project.db_id),
                            cls.__name__,
                        )
                        development_logger.error(
                            "Failed pretreatment for project %s in state %s",
                            str(project.db_id),
                            cls.__name__,
                        )
                        cls.pretreatment_error(project)

        add_cronjob(
            pretreatment_execution,
            "* * * * *",
            f"Pretreatment for State {cls.__name__}",
        )

    @classmethod
    def get_notifications(cls) -> int:
        """
        Returns the number of notifications currently active for this state.

        :return: The number of notifications
        :rtype: int
        """
        return (
            sum(
                [
                    [
                        cls.task_assignee(project, task_id)
                        for task_id in cls.get_task_ids()
                    ].count(None)
                    for project in cls.get_state_projects()
                ]
            )
            if len(cls.get_task_ids()) > 0
            else 0
        )

    @classmethod
    def get_state_projects(cls, exclude_pretreatment: bool = True) -> list[Project]:
        """
        Returns a list of all projects that are currently active in this state.

        :return: A list of all projects in this state
        :rtype: list[Project]
        """
        db_manager = DatabaseManager()

        all_projects: list[Project] = db_manager.get_items(Project)
        if all_projects is None:
            return []
        return [
            project
            for project in all_projects
            if cls.__name__ in project.state_machine.current_states()
            and (
                not exclude_pretreatment
                or "PRETREATMENT" not in cls.get_current_internal_states(project)
            )
        ]

    @classmethod
    def trigger_event(
        cls,
        project: Project,
        value: str | list[str] | None = None,
        comment: str | None = None,
        by: str | None = None,
    ) -> bool:
        """
        Triggers an event on the global state machine of a project.

        :param project: The project to add the event to
        :type project: Project
        :param value: The content of the event
        :type value: str | list[str] | None
        :param comment: An optional human-readable comment
        :type comment: str | None
        :param by: Who triggered the event
        :type by: str | None
        :return: If the event was triggered successfully or not
        :rtype: bool
        """
        db_manager = DatabaseManager()
        project.state_machine.add_event(Event(cls.__name__, value, comment, by))
        new_states = project.state_machine.current_states().copy()
        if cls.__name__ not in new_states:
            fetched_storage = db_manager.get_item(
                TempStateStorage,
                search_filter={
                    "$and": [
                        {"state_id": cls.__name__},
                        {"project_id": str(project.db_id)},
                    ]
                },
            )
            if fetched_storage is not None:
                db_manager.delete_item(fetched_storage)
        for period in project.data_deletion_periods:
            if period.state_id in new_states:
                db_manager.add_item(
                    DataDeletionEntry(
                        project_oid=str(project.db_id),
                        key=period.key,
                        deletion_date=(
                            datetime.now(tz=timezone.utc) + period.additional_period
                        ),
                    )
                )
        inserted_id = db_manager.add_item(project)

        return inserted_id is not None

    @classmethod
    def get_persistent_storage(cls) -> dict[str, Any]:
        """
        Fetches the persistent storage of the state.

        :return: The persistent storage
        :rtype: dict[str, Any]
        """
        db_manager = DatabaseManager()
        fetched_storage = db_manager.get_item(
            PersistentStateStorage, search_filter={"state_id": cls.__name__}
        )
        if fetched_storage is None:
            return {}
        return fetched_storage.content

    @classmethod
    def set_persistent_storage(cls, content: dict[str, Any]) -> bool:
        """
        Updates the persistent storage of the state.

        :param content: The persistent storage content
        :type content: dict[str, Any]
        :return: If the persistent storage was updated successfully or not
        :rtype: bool
        """
        db_manager = DatabaseManager()
        fetched_storage = db_manager.get_item(
            PersistentStateStorage, search_filter={"state_id": cls.__name__}
        )
        if fetched_storage is None:
            fetched_storage = PersistentStateStorage(state_id=cls.__name__, content={})
        fetched_storage.content = content.copy()
        oid = db_manager.add_item(fetched_storage)
        return oid is not None

    @classmethod
    def get_project_storage(cls, project: Project) -> dict[str, Any]:
        """
        Fetches the temporary storage of the state for a given project.

        :param project: The corresponding project
        :type project: Project

        :return: The temporary storage content
        :rtype: dict[str, Any]
        """
        db_manager = DatabaseManager()
        fetched_storage = db_manager.get_item(
            TempStateStorage,
            search_filter={
                "$and": [{"state_id": cls.__name__}, {"project_id": str(project.db_id)}]
            },
        )
        if fetched_storage is None:
            return {}
        return fetched_storage.content

    @classmethod
    def set_project_storage(cls, project: Project, content: dict[str, Any]) -> bool:
        """
        Updates the temporary storage of the state for a given project.

        :param project: The corresponding project
        :type project: Project
        :param content: The persistent storage content
        :type content: dict[str, Any]
        :return: If the temporary storage was updated successfully or not
        :rtype: bool
        """
        db_manager = DatabaseManager()
        fetched_storage = db_manager.get_item(
            TempStateStorage,
            search_filter={
                "$and": [{"state_id": cls.__name__}, {"project_id": str(project.db_id)}]
            },
        )
        state_machine = cls.get_internal_state_machine()
        if fetched_storage is None:
            fetched_storage = TempStateStorage(
                state_id=cls.__name__,
                project_id=str(project.db_id),
                content={},
                state_machine=state_machine,
            )
        fetched_storage.content = content.copy()
        oid = db_manager.add_item(fetched_storage)
        return oid is not None

    @classmethod
    def get_current_internal_states(cls, project: Project) -> list[str]:
        """
        Returns a list of active states inside the state's internal state machine.

        :param project: The project for which to retrieve the states
        :type project: Project
        :return: A list of all active states
        :rtype: list[str]
        """
        db_manager = DatabaseManager()

        fetched_storage = db_manager.get_item(
            TempStateStorage,
            search_filter={
                "$and": [{"state_id": cls.__name__}, {"project_id": str(project.db_id)}]
            },
        )
        if fetched_storage is None:
            state_machine = cls.get_internal_state_machine()
        else:
            state_machine = fetched_storage.state_machine
        return state_machine.current_states()

    @classmethod
    def trigger_internal_event(cls, project: Project, event: Event) -> bool:
        """
        Triggers an event on the internal state machine of a project in this state.

        :param project: The project to add the event to
        :type project: Project
        :param event: The content of the event
        :type event: str | list[str] | None
        :return: If the event was triggered successfully or not
        :rtype: bool
        """
        db_manager = DatabaseManager()

        fetched_temp_storage = db_manager.get_item(
            TempStateStorage,
            search_filter={
                "$and": [{"state_id": cls.__name__}, {"project_id": str(project.db_id)}]
            },
        )
        if fetched_temp_storage is None:
            fetched_temp_storage = TempStateStorage(
                state_id=cls.__name__,
                project_id=str(project.db_id),
                content={},
                state_machine=cls.get_internal_state_machine(),
            )

        fetched_temp_storage.state_machine.add_event(event)
        oid = db_manager.add_item(fetched_temp_storage)
        return oid is not None

    @classmethod
    def assign_task(cls, project: Project, task_id: str, username: str) -> bool:
        """
        Assigns a task to a user.

        :param project: The corresponding project
        :type project: Project
        :param task_id: The ID of the task to assign
        :type task_id: str
        :param username: The username of the user to assign the task to
        :type username: str
        :return: If the task was assigned successfully or not
        :rtype: bool
        """
        project_storage = cls.get_project_storage(project)
        if cls.task_assignee(project, task_id) is not None:
            return False
        if "assigned_tasks" not in project_storage:
            project_storage["assigned_tasks"] = []
        project_storage["assigned_tasks"].append(
            {"project_id": str(project.db_id), "task_id": task_id, "username": username}
        )
        response = cls.set_project_storage(project, project_storage)
        db_manager = DatabaseManager()
        frontend_menu_item = db_manager.get_item(
            FrontendMenuItem, search_filter={"id": cls.__name__}
        )
        try:
            frontend_menu_item.notifications = cls.get_notifications()
            db_manager.add_item(frontend_menu_item)
        except Exception:
            pass
        return response

    @classmethod
    def unassign_task(cls, project: Project, task_id: str) -> bool:
        """
        Unassigns a task from a user.

        :param project: The corresponding project
        :type project: Project
        :param task_id: The ID of the task to unassign
        :type task_id: str
        :return: If the task was unassigned successfully or not
        :rtype: bool
        """
        project_storage = cls.get_project_storage(project)
        if "assigned_tasks" not in project_storage:
            return True
        index_to_remove = None
        for i in range(len(project_storage["assigned_tasks"])):
            if (
                "project_id" in project_storage["assigned_tasks"][i]
                and "task_id" in project_storage["assigned_tasks"][i]
                and "username" in project_storage["assigned_tasks"][i]
                and project_storage["assigned_tasks"][i]["project_id"]
                == str(project.db_id)
                and project_storage["assigned_tasks"][i]["task_id"] == task_id
            ):
                index_to_remove = i
        if index_to_remove is None:
            return True
        project_storage["assigned_tasks"].pop(index_to_remove)
        response = cls.set_project_storage(project, project_storage)
        db_manager = DatabaseManager()
        frontend_menu_item = db_manager.get_item(
            FrontendMenuItem, search_filter={"id": cls.__name__}
        )
        try:
            frontend_menu_item.notifications = cls.get_notifications()
            db_manager.add_item(frontend_menu_item)
        except Exception:
            pass
        return response

    @classmethod
    def task_assignee(cls, project: Project, task_id: str) -> str | None:
        """
        Returns the current assignee of a task.

        :param project: The corresponding project
        :type project: Project
        :param task_id: The ID of the task
        :type task_id: str
        :return: The username of the assignee of the task is assigned
        :rtype: str | None
        """
        project_storage = cls.get_project_storage(project)
        if "assigned_tasks" not in project_storage:
            return None
        for entry in project_storage["assigned_tasks"]:
            if (
                "project_id" in entry
                and "task_id" in entry
                and "username" in entry
                and entry["project_id"] == str(project.db_id)
                and entry["task_id"] == task_id
            ):
                return entry["username"]
        return None

    @classmethod
    def add_permission(cls, role: CoreRoleName | str) -> bool:
        """
        Adds the permissions to use the state to a certain role.

        :param role: The role
        :type role: CoreRoleName | str
        :return: Whether the permission was successfully added or not
        """
        db_manager = DatabaseManager()
        role = db_manager.get_item(
            Role,
            search_filter={
                "name": role.value if isinstance(role, CoreRoleName) else role
            },
        )
        if role is None:
            return False
        role.add_permission("POST", f"/action/{cls.__name__}/*")
        role.add_permission("GET", f"/tasks/{cls.__name__}")
        role.add_permission("GET", f"/tasks/{cls.__name__}/*")
        role.add_permission("POST", f"/tasks/{cls.__name__}/assign")
        role.add_permission("DELETE", f"/tasks/{cls.__name__}/assign")
        oid = db_manager.add_item(role)
        return oid is not None

    @classmethod
    def add_frontend_menu_item(
        cls, name: str, icon: FrontendMenuItemIcon | None = None
    ) -> bool:
        """
        Adds a frontend menu item for this state.

        :param name: The displayed name
        :type name: str
        :param icon: The icon to display
        :type icon: FrontendMenuItemIcon | None
        :return: Whether the item was successfully added or not
        """
        db_manager = DatabaseManager()
        items = db_manager.get_items(FrontendMenuItem)
        if items is None:
            return False
        if cls.__name__ not in [item.id for item in items]:
            new_item = FrontendMenuItem(
                id=cls.__name__, name=name, icon=icon, keyword="state"
            )
            new_item.add_required_permission("POST", f"/action/{cls.__name__}/*")
            new_item.add_required_permission("GET", f"/tasks/{cls.__name__}")
            new_item.add_required_permission("POST", f"/tasks/{cls.__name__}/assign")
            oid = db_manager.add_item(new_item)
            return oid is not None
        return True

    @classmethod
    def get_basic_form(cls, project: Project, task_id: str) -> FrontendForm:
        """
        Creates a basic frontend form.

        :param project: The project for that the form is for
        :type project: Project
        :param task_id: The correlated task ID
        :type task_id: str
        :return: A frontend form
        :rtype: FrontendForm
        """
        return FrontendForm(
            submit_button="Submit",
            submit_endpoint=f"/action/{cls.__name__}/{str(project.db_id)}/{task_id}",
        )
