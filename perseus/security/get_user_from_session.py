from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from starlette.requests import Request

from perseus.datamanager import ActiveSession, DatabaseManager, Person

from .get_token_username import get_token_username


def get_user_from_session(request: Request, throw: bool = False) -> Optional[Person]:
    """
    Retrieve the authenticated user represented by the request's session cookie.

    The cookie JWT identifies a username. The username must also have a live,
    unblocked ActiveSession entry before it is accepted as the current user.
    """
    forbidden_exception = HTTPException(status_code=403, detail="Forbidden")
    token = request.cookies.get("session", None)

    if token is None:
        if throw:
            raise forbidden_exception
        return None

    username = get_token_username(token)
    if username is None:
        if throw:
            raise forbidden_exception
        return None

    db_manager = DatabaseManager()
    active_sessions = db_manager.get_items(
        ActiveSession,
        search_filter={
            "username": username,
            "blocked": False,
        },
    )
    now = datetime.now(tz=timezone.utc)
    has_active_session = any(
        active_session.expires > now for active_session in active_sessions or []
    )
    if not has_active_session:
        if throw:
            raise forbidden_exception
        return None

    user = db_manager.get_item(Person, search_filter={"username": username})
    if user is None and throw:
        raise forbidden_exception

    return user
