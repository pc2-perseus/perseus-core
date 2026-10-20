from perseus.config import LDAP_USER_FILTER
from perseus.datamanager import DatabaseManager, Role
from perseus.security.ldap import ldap_data


def get_user_roles(username: str) -> list[str]:
    """
    Retrieves the roles for the given user.

    :param username: The given username
    :type username: str
    :return: A list of roles for the given user
    :rtype: list[str]
    """
    db_manager = DatabaseManager()

    _search_filter = LDAP_USER_FILTER.replace("{username}", username)
    ldap_user_data = ldap_data(
        search_filter=_search_filter,
        return_user_data=True,
    )
    ldap_groups = ldap_user_data["groups"] if "groups" in ldap_user_data else []

    roles = []
    all_roles = db_manager.get_items(Role)

    if all_roles is not None:
        for role in all_roles:
            if username in role.users or any(
                ldap_group in ldap_groups for ldap_group in role.groups
            ):
                roles.append(role.name)

    return roles
