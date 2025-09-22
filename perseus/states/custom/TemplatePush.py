"""
Use this template if you want to add a new push state to PERSEUS.
If you want to use a basic state (which has actual functionality) check out TemplateBasic.py.
Please note that you have to add your new state to the __init__.py file in the custom states directory to enable it.
"""

from perseus.utils import add_cronjob

from ..PushState import PushState


class TemplatePush(PushState):  # Replace "TemplatePush" with your custom state name
    @classmethod
    def initialize(cls):
        add_cronjob(
            TemplatePush.push_projects,
            "*/2 * * * *",  # in this example every 2 minutes
            f"{TemplatePush.__name__} push_projects",  # Change name if necessary - this name will be in the logs
        )
