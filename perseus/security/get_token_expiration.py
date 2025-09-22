from datetime import datetime, timezone
import jwt

from .get_public_key import get_public_key


def get_token_expiration(token: str | None) -> datetime | None:
    """
    Get the username related to an authentication token

    :param token: The authentication token
    :type token: str | None
    :return: The expiration date if available
    :rtype: datetime | None
    """
    if token is None:
        return None
    try:
        decoded_token = jwt.decode(token, get_public_key(), algorithms=["RS256"])
        return datetime.fromtimestamp(decoded_token["exp"], tz=timezone.utc)
    except jwt.exceptions.InvalidTokenError:
        return None
    except KeyError:
        return None
