from perseus.datamanager import DatabaseManager, ActiveSession, Role
from perseus.security.ldap import ldap_data
from perseus.config import LDAP_USER_FILTER


def get_user_permissions(username: str) -> list[tuple[str, str]]:
    """
    Retrieves the permissions for the given user.

    :param username: The given username
    :type username: str
    :return: A list of permissions for the given user
    :rtype: list[tuple[str, str]]
    """
    db_manager = DatabaseManager()

    session = db_manager.get_item(ActiveSession, search_filter={"username": username})
    if session is None:
        return []
    if session.username == username:
        if session.blocked:
            return []
        if session.is_api_token:
            return [
                (permission[0], permission[1]) for permission in session.api_permissions
            ]

    permissions = []
    _search_filter = LDAP_USER_FILTER.replace("{username}", username)
    ldap_user_data = ldap_data(search_filter=_search_filter, return_user_data=True)
    # ldap_user_data = ldap_data(username)
    ldap_groups = ldap_user_data["groups"] if "groups" in ldap_user_data else []

    all_roles = db_manager.get_items(Role)

    if all_roles is not None:
        for role in all_roles:
            if username in role.users or any(
                ldap_group in ldap_groups for ldap_group in role.groups
            ):
                permissions.extend(role.permissions)
    return permissions
