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
    timeout: int = 3600,
) -> str | None:
    job_id = str(uuid.uuid4())

    token_dict: dict = {
        "user": job_id,
        "exp": datetime.now(tz=timezone.utc) + timedelta(seconds=timeout),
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
            expires=datetime.now(tz=timezone.utc) + timedelta(seconds=timeout),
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
                "timeout": timeout,
            },
        )
    except (requests.exceptions.RequestException, requests.exceptions.Timeout) as e:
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
        )
        return None
    return job_id
