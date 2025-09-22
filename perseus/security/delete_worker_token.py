import jwt

from perseus.datamanager import DatabaseManager, ActiveSession

from .get_public_key import get_public_key


def delete_worker_token(token: str | None = None):
    if token is None:
        return
    try:
        decoded_token = jwt.decode(token, get_public_key(), algorithms=["RS256"])
        if "jti" in decoded_token and decoded_token["jti"] is not None:
            db_manager = DatabaseManager()
            session = db_manager.get_item(
                ActiveSession, search_filter={"username": decoded_token["jti"]}
            )
            if session is None:
                return
            db_manager.delete_item(session)

    except jwt.exceptions.InvalidTokenError:
        return
    except KeyError:
        return
