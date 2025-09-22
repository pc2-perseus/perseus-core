import os
import pathlib
from datetime import datetime, timedelta, timezone

from perseus.utils import add_cronjob
from perseus.logger import production_logger, development_logger
from perseus.config import LOGS_STORE_PERIOD

from .BaseService import BaseService


class LogRotation(BaseService):
    @classmethod
    def initialize(cls):
        def ensure_log_rotation():
            production_logger.info("Ensuring log rotation")
            development_logger.info("Ensuring log rotation")

        def delete_old_logs():
            now = datetime.now(timezone.utc)
            for entry in os.listdir(
                f"{pathlib.Path(__file__).parent.resolve()}/../../logs"
            ):
                try:
                    # pylint: disable=W0718
                    name, ext = entry.rsplit(".", 1)
                    name = name.replace("-dev", "")
                    if name != "today" and ext == "log":
                        log_datetime = datetime.fromisoformat(f"{name}T00:00:00+00:00")
                        if log_datetime + timedelta(days=LOGS_STORE_PERIOD) < now:
                            os.remove(
                                f"{pathlib.Path(__file__).parent.resolve()}/../../logs/{entry}"
                            )
                            production_logger.info("Deleted log file %s", entry)
                except Exception:  # noqa
                    production_logger.warning(
                        "Cannot check if logfile '%s' has to be deleted", entry
                    )
                    development_logger.warning(
                        "Cannot check if logfile '%s' has to be deleted",
                        entry,
                        exc_info=True,
                    )

        add_cronjob(ensure_log_rotation, "0 0 * * *")
        add_cronjob(delete_old_logs, "1 0 * * *")
