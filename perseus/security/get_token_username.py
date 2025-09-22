import jwt

from .get_public_key import get_public_key


def get_token_username(token: str | None) -> str | None:
    """
    Get the username related to an authentication token

    :param token: The authentication token
    :type token: str | None
    :return: The username if available
    :rtype: str | None
    """
    if token is None:
        return None
    try:
        decoded_token = jwt.decode(token, get_public_key(), algorithms=["RS256"])
        return decoded_token["user"]
    except jwt.exceptions.InvalidTokenError:
        return None
    except KeyError:
        return None
