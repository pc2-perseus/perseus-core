from typing import Optional

from fastapi import HTTPException
from starlette.datastructures import Headers

from perseus.datamanager import DatabaseManager, Person

PERSON_OID_HEADER_FIELD = "perseus-person-oid"


def get_user_from_headers(
    headers: dict[str, str] | Headers | None = None, throw: bool = False
) -> Optional[Person]:
    """
    Retrieve a user record from headers if a valid person identifier is present.

    This function examines the provided headers for a specific key that identifies
    a person through an object identifier (OID). If the identifier is present and
    matches a record in the database, the corresponding person record is retrieved
    and returned. If the identifier is missing or invalid, the function returns None.

    :param headers: A collection of request headers to be checked for the presence
        of the person OID.
    :param throw:  If true and the header is missing or the user does not exist, raise
        a 404 Forbidden exception.

    :return: An instance of the Person class if a valid match is found,
        or None if the identifier is missing or does not correspond to a record in
        the database.
    """
    forbidden_exception = HTTPException(status_code=403, detail="Forbidden")

    if headers is None:
        if throw:
            raise forbidden_exception
        return None

    if isinstance(headers, Headers):
        headers = {key: headers.get(key) for key in headers.keys()}

    person_oid = headers.get(PERSON_OID_HEADER_FIELD)
    if person_oid is None:
        if throw:
            raise forbidden_exception
        return None

    db_manager = DatabaseManager()
    user = db_manager.get_item(Person, oid=person_oid)

    if user is None and throw:
        raise forbidden_exception

    return user


def is_user_authenticated_via_header(headers: dict[str, str] | None = None) -> bool:
    """
    Checks if a user is authenticated via the provided headers.

    This function extracts a possible user from the provided headers
    and checks if the user is authenticated. It evaluates whether a user
    exists based on the given headers and returns the result.

    Args:
        headers (dict[str, str] | None): A dictionary containing HTTP headers
        or None if no headers are provided.

    Returns:
        bool: True if a valid user is authenticated using the provided headers,
        otherwise False.
    """
    user = get_user_from_headers(headers)
    return user is not None
