from perseus.datamanager import DatabaseManager
from perseus.utils import add_cronjob, rotate_backups
from perseus.config import (
    BACKUP_KEEP_DAILY,
    BACKUP_KEEP_MONTHLY,
    BACKUP_KEEP_WEEKLY,
    BACKUP_PATH,
    CREATE_BACKUPS,
)

from .BaseService import BaseService


class Backups(BaseService):
    @classmethod
    def initialize(cls):

        def execute_backup():
            db_manager = DatabaseManager()
            # rotation only runs after a backup was created - as long as
            # backups fail, the existing ones are the last copy of the data
            # and are kept past their window instead of ageing out unnoticed
            if db_manager.execute_backup():
                rotate_backups(
                    BACKUP_PATH,
                    BACKUP_KEEP_DAILY,
                    BACKUP_KEEP_WEEKLY,
                    BACKUP_KEEP_MONTHLY,
                )

        if CREATE_BACKUPS:
            add_cronjob(execute_backup, "0 3 * * *")
