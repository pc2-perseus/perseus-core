import jwt

from perseus import config
from perseus.logger import production_logger

from .get_public_key import get_public_key
from .get_user_permissions import get_user_permissions


def check_authentication(
    endpoint: str, method: str, token: str | None = None
) -> bool | None:
    """
    Checks if a certain endpoint can be entered

    :param endpoint: The endpoint path
    :type endpoint: str
    :param method: The HTTP method
    :type method: str
    :param token: The session or API token if available
    :type token: str | None
    :return: If the endpoint can be entered
    :rtype: bool
    """

    if (endpoint in config.ACCESS_WITHOUT_AUTHORIZATION) or (
        endpoint in ["/login", "/validate", "/version"]
    ):
        return True
    if token is None:
        return None
    try:
        decoded_token = jwt.decode(token, get_public_key(), algorithms=["RS256"])
        username = decoded_token["user"]
        permissions = get_user_permissions(username)
        permissions.extend(
            [
                ("GET", "/menu-items"),
                ("POST", "/logout"),
                ("GET", "/country"),
                ("GET", "/country/*"),
                ("GET", "/tasks/assigned"),
            ]
        )
        all_possible_endpoints = [endpoint]
        endpoint_parts = endpoint.split("/")
        for i in range(2, len(endpoint_parts)):
            all_possible_endpoints.append("/" + "/".join(endpoint_parts[1:i]) + "/*")
        return any(
            endpoint_item
            for endpoint_item in all_possible_endpoints
            if (method, endpoint_item) in permissions
        )
    except jwt.exceptions.InvalidTokenError as e:
        production_logger.warning("Invalid token was used - %s (%s)", str(e), token)
        return None
    except KeyError:
        return None
