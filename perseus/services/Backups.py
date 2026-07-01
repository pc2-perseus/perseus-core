import os

from perseus.datamanager import DatabaseManager
from perseus.utils import add_cronjob
from perseus.config import CREATE_BACKUPS

from .BaseService import BaseService


class Backups(BaseService):
    @classmethod
    def initialize(cls):

        def execute_backup():
            db_manager = DatabaseManager()
            db_manager.execute_backup()

        if CREATE_BACKUPS:
            add_cronjob(execute_backup, "0 3 * * *")
