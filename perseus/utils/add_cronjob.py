import inspect
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Callable
import asyncio
from aiocron import crontab


from perseus.logger import production_logger

executor = ThreadPoolExecutor()


def add_cronjob(job: Callable, spec: str, name: str | None = None) -> bool:
    """
    Adds a cronjob to PERSEUS.

    :param job: The function to be executed as cronjob
    :type job: Callable
    :param spec: Definition on when to run the cronjob
    (identical to crontab entries, see https://en.wikipedia.org/wiki/Cron)
    :type spec: str
    :param name: Name of the cronjob (if None is given, it will use the name of the function)
    :type name: str | None
    :return: If the cronjob has been added (False if spec is not valid)
    :rtype: bool
    """
    if re.match(
        r"^(\*|(?:\d+|\*)(?:[-/,]\d+|\*)*)(\s+(\*|(?:\d+|\*)(?:[-/,]\d+|\*)*)){4}$",
        spec,
    ):

        async def job_wrapper():
            production_logger.info(
                "Cronjob %s started", job.__name__ if name is None else name
            )
            if inspect.iscoroutinefunction(job):
                await job()
            else:
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(executor, job)
            production_logger.info(
                "Cronjob %s finished", job.__name__ if name is None else name
            )

        crontab(spec, func=job_wrapper)
        return True
    return False
