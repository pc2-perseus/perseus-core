import ldap3
from ldap3.core.exceptions import (
    LDAPException,
    LDAPSocketOpenError,
    LDAPInvalidFilterError,
)

from perseus.logger import development_logger, production_logger

from .ldap_server import ldap_server

from perseus.config import (
    LDAP_BASE_DN,
    LDAP_BIND_USER_DN,
    LDAP_BIND_PASSWORD,
    LDAP_USER_FILTER,
    LDAP_USER_EMAIL_ATTRIBUTE,
    LDAP_USER_FULL_NAME_ATTRIBUTE,
    LDAP_USER_GROUPS_ATTRIBUTE,
    LDAP_USER_ATTRIBUTE,
)


def ldap_data(
    search_filter: str, return_user_data: bool = False, check_only: bool = False
) -> dict | bool:
    """
    Fetches LDAP (user) information

    :param search_filter: The LDAP search filter
    :type search_filter: str
    :param return_user_data: Return a pre-defined dictionary of the users data: username, groups, mail_address, common_name. Make sure that the search filter returns an user object
    :type return_user_data: bool
    :param check_only: Only check whether the user exists in LDAP. If yes, True will be returned. False otherwise.
    :type check_only: bool
    :return: The returned user data. If check_only is True, bool will be returned
    :rtype: dict
    """

    if LDAP_BASE_DN is None:
        development_logger.error(
            "Could not open a connection to the LDAP server. Missing environment variable LDAP_BASE_DN!"
        )
        return {}

    server = ldap_server()

    try:
        bind_conn = ldap3.Connection(
            server=server,
            read_only=True,
            client_strategy=ldap3.SYNC,
            user=LDAP_BIND_USER_DN,
            password=LDAP_BIND_PASSWORD,
            auto_bind=True,
            raise_exceptions=True,
        )
    except LDAPSocketOpenError:
        development_logger.error(
            "Error connecting to LDAP server (timeout?)", exc_info=True
        )
        return {}
    except LDAPException:
        production_logger.error("Could not connect to LDAP server")
        development_logger.error("Could not connect to LDAP server", exc_info=True)
        return {}

    search_attributes = [
        LDAP_USER_ATTRIBUTE,
        LDAP_USER_FULL_NAME_ATTRIBUTE,
        LDAP_USER_EMAIL_ATTRIBUTE,
        LDAP_USER_GROUPS_ATTRIBUTE,
    ]

    try:
        if not bind_conn.search(
            search_base=LDAP_BASE_DN,
            search_filter=search_filter,
            search_scope=ldap3.SUBTREE,
            attributes=search_attributes,
        ):
            production_logger.info(
                f"Could not fetch data using ldap filter {search_filter}. Maybe the user does not exists or we do not have access to fetch data."
            )
            development_logger.info(
                f"Could not fetch data using ldap filter {search_filter}. Maybe the user does not exists or we do not have access to fetch data."
            )
            return {}
    except LDAPInvalidFilterError:
        development_logger.error(
            f"[LDAP error] Could not perform user search! Faulty LDAP_USER_FILTER! {LDAP_USER_FILTER}"
        )
        return {}

    if check_only is True:
        if len(bind_conn.entries) >= 1:
            return True
        else:
            return False

    if return_user_data is True:
        user = bind_conn.entries[0]

        _username = user.entry_attributes_as_dict[LDAP_USER_ATTRIBUTE][0]
        _user_full_name = user.entry_attributes_as_dict[LDAP_USER_FULL_NAME_ATTRIBUTE][
            0
        ]
        _user_mail_address = user.entry_attributes_as_dict[LDAP_USER_EMAIL_ATTRIBUTE][0]
        _user_groups = user.entry_attributes_as_dict[LDAP_USER_GROUPS_ATTRIBUTE]

        return {
            "username": _username,
            "groups": _user_groups,
            "mail_address": _user_mail_address,
            "common_name": _user_full_name,
        }

    entries = bind_conn.entries
    bind_conn.unbind()

    return entries
