import os

from perseus.datamanager import DatabaseManager
from perseus.utils import add_cronjob
from perseus.config import CREATE_BACKUPS, RESTORE_BACKUPS, PERSEUS_BACKUP_RESTORE_ID

from .BaseService import BaseService


class Backups(BaseService):
    @classmethod
    def initialize(cls):

        def execute_backup():
            db_manager = DatabaseManager()
            db_manager.execute_backup()

        def restore():
            if PERSEUS_BACKUP_RESTORE_ID is not None:
                db_manager = DatabaseManager()
                db_manager.restore_from_backup(PERSEUS_BACKUP_RESTORE_ID)

        if CREATE_BACKUPS:
            add_cronjob(execute_backup, "0 3 * * *")

        if RESTORE_BACKUPS:
            add_cronjob(restore, "* * * * *")
