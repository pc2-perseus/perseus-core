"""
Use this template if you want to add a new service to PERSEUS.
Please note that you have to add your new service to the __init__.py file in the custom service directory to enable it.
"""

from typing import Any

from perseus.security import CoreRoleName
from perseus.utils import add_cronjob

from ..BaseService import BaseService
from ...datamanager import Project


class Template(BaseService):
    @classmethod
    def initialize(cls):
        # You have to add permission for every role that should be able to work on this service, like
        Template.add_permission(CoreRoleName.OWNER)

        # To display a menu item in the frontend, add the following line
        # (the second parameter sets the icon displayed on the menu item; check out the documentation for all options)
        Template.add_frontend_menu_item("Menu Item Text", "Business")

        # You can also add cronjobs by creating a job
        def my_cronjob():
            pass  # add some functionality here

        # and adding the job to the system
        add_cronjob(my_cronjob, "* * * * *")

    @BaseService.on_event("Project.update")
    @classmethod
    def handle_event(cls, project: Project, old: Project):
        # This method handles events that are triggered by the datamanager
        pass

    @classmethod
    def handle_get(cls, path: str, **kwargs) -> dict[str, Any]:
        # This method handles incoming GET requests
        return {}

    @classmethod
    def handle_post(cls, path: str, **kwargs) -> dict[str, Any]:
        # This method handles incoming POST requests
        return {}

    @classmethod
    def handle_delete(cls, path: str, **kwargs) -> dict[str, Any]:
        # This method handles incoming DELETE requests
        return {}
