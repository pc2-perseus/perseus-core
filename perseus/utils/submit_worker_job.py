import uuid
from urllib.parse import urlparse
from datetime import datetime, timezone, timedelta
from typing import Any

import jwt
import requests

from perseus.config import PERSEUS_PATH_PREFIX
from perseus.datamanager import DatabaseManager, ActiveSession
from perseus.logger import production_logger, development_logger
from perseus.security import get_private_key


def submit_worker_job(
    worker_url: str,
    payload: dict[str, Any],
    callback_url: str,
    request_timeout: int = 5,
    worker_timeout: int = 3600,
) -> str | None:
    """

    This method can be used to execute a PERSEUS worker job.

    Args:
        worker_url (str): The URL to the PERSEUS worker.
        payload (dict[str, Any]): Any data you want to submit with the job.
        callback_url (str): The URL the worker should request as callback, usually a service.
        request_timeout (int, optional): Connection timeout in seconds for the initial POST request to `worker_url`. Specifies how long to wait for the worker endpoint to respond before failing. Defaults to 5.
        worker_timeout (int, optional): Maximum execution time in seconds for the worker to complete the submitted task. Defines how long to wait for the worker to finish processing after the job has beed successfully submitted. Defaults to 3600.

    Returns:
        str | None: Returns the assigned worker job id or None in case of an error
    """
    job_id = str(uuid.uuid4())

    token_dict: dict = {
        "user": job_id,
        "exp": datetime.now(tz=timezone.utc) + timedelta(seconds=worker_timeout),
        "nbf": datetime.now(tz=timezone.utc),
        "jti": job_id,
    }
    jwt_token: str = jwt.encode(token_dict, get_private_key(), algorithm="RS256")

    endpoint = urlparse(callback_url).path

    if len(PERSEUS_PATH_PREFIX) > 0 and PERSEUS_PATH_PREFIX != "/":
        endpoint = endpoint.replace(PERSEUS_PATH_PREFIX, "")

    db_manager = DatabaseManager()
    db_manager.add_item(
        ActiveSession(
            username=job_id,
            expires=datetime.now(tz=timezone.utc) + timedelta(seconds=worker_timeout),
            is_api_token=True,
            blocked=False,
            one_time_use=True,
            api_permissions=[("POST", endpoint)],
        )
    )

    try:
        response = requests.post(
            worker_url,
            json={
                "payload": payload,
                "callback_url": callback_url,
                "token": jwt_token,
                "job_id": job_id,
                "timeout": worker_timeout,
            },
            timeout=request_timeout,
        )
    except requests.exceptions.Timeout as e:
        production_logger.error(
            "Failed to submit worker job due to a timeout error. Worker job %s cannot access %s",
            job_id,
            worker_url,
        )
        development_logger.error(
            "Failed to submit worker job due to a timeout error. Worker job %s cannot access %s",
            job_id,
            worker_url,
            exc_info=True,
        )
        return None
    except requests.exceptions.RequestException as e:
        production_logger.error(
            "Failed to submit worker job %s to %s", job_id, worker_url
        )
        development_logger.error(
            "Failed to submit worker job %s to %s",
            job_id,
            worker_url,
            exc_info=True,
        )
        return None
    if response.status_code != 200:
        production_logger.error(
            "Failed to submit worker job %s to %s, received status code %i",
            job_id,
            worker_url,
            response.status_code,
        )
        development_logger.error(
            "Failed to submit worker job %s to %s, received status code %i",
            job_id,
            worker_url,
            response.status_code,
            exc_info=True,
        )
        return None
    return job_id
