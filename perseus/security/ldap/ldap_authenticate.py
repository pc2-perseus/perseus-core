import ldap3
from ldap3.core.exceptions import (
    LDAPException,
    LDAPInvalidCredentialsResult,
    LDAPSocketOpenError,
    LDAPInvalidFilterError,
)
from ldap3.utils.conv import escape_filter_chars

from perseus.logger import development_logger, production_logger

from .ldap_server import ldap_server

from perseus.config import (
    LDAP_BASE_DN,
    LDAP_BIND_USER_DN,
    LDAP_BIND_PASSWORD,
    LDAP_USER_FILTER,
    LDAP_RECEIVE_TIMEOUT,
    LDAP_ALLOWED_GROUPS,
    LDAP_USER_GROUPS_ATTRIBUTE,
)


def ldap_authenticate(username: str, password: str) -> bool:
    """
    Authenticates a user against LDAP

    :param username: The username
    :type username: str
    :param password: The password
    :type password: str
    :return: If the authentication was successful
    :rtype: bool
    """

    if LDAP_BASE_DN is None:
        development_logger.error(
            "Could not open a connection to the LDAP server. Missing environment variable LDAP_BASE_DN!"
        )
        return False

    server = ldap_server()

    try:
        bind_conn = ldap3.Connection(
            server,
            user=LDAP_BIND_USER_DN,
            password=LDAP_BIND_PASSWORD,
            auto_bind=True,
            receive_timeout=LDAP_RECEIVE_TIMEOUT,
            raise_exceptions=True,
        )
    except LDAPSocketOpenError:
        development_logger.error(
            "Error connecting to LDAP server (timeout?)", exc_info=True
        )
        return False
    except LDAPException:
        development_logger.error("Error connecting to LDAP server", exc_info=True)
        return False

    escaped_username = escape_filter_chars(username, "utf-8")
    user_search_filter = LDAP_USER_FILTER.replace("{username}", escaped_username)
    try:
        if not bind_conn.search(
            search_base=LDAP_BASE_DN,
            search_filter=user_search_filter,
            attributes=ldap3.ALL_ATTRIBUTES,
        ):
            production_logger.info(f"LDAP error - Cannot find user {username}")
            development_logger.info(
                f"[LDAP error] Cannot find user {username} with search filter {LDAP_USER_FILTER} and bind user {LDAP_BIND_USER_DN}"
            )
            return False
    except LDAPInvalidFilterError:
        development_logger.error(
            f"[LDAP error] Could not perform user search! Faulty LDAP_USER_FILTER! {LDAP_USER_FILTER}"
        )
        return False

    if len(bind_conn.entries) == 0:
        production_logger.info(f"LDAP error - Cannot find user {username}")
        development_logger.info(
            f"[LDAP error] Cannot find user {username} with bind user {LDAP_BIND_USER_DN}"
        )
        return False

    user = bind_conn.entries[0]
    user_dn = user.entry_dn

    # finally try to authenticate the user against the LDAP server
    try:
        user_conn = ldap3.Connection(
            server,
            user=user_dn,
            password=password,
            auto_bind=True,
            receive_timeout=LDAP_RECEIVE_TIMEOUT,
            raise_exceptions=True,
        )
    except LDAPInvalidCredentialsResult:
        production_logger.info("Authentication failed for user %s", username)
        return False
    except LDAPSocketOpenError:
        development_logger.error(
            "Error connecting to the LDAP server (timeout?)", exc_info=True
        )
        return False
    except LDAPException:
        production_logger.error("Could not connect to LDAP server")
        development_logger.error("Could not connect to LDAP server", exc_info=True)
        return False

    user_conn.unbind()

    if len(LDAP_ALLOWED_GROUPS) >= 1:
        user_groups = user.entry_attributes_as_dict[LDAP_USER_GROUPS_ATTRIBUTE]

        if not any(group in user_groups for group in LDAP_ALLOWED_GROUPS):
            production_logger.info(
                f"LDAP: The user {username} is not allowed to login into PERSEUS!"
            )
            bind_conn.unbind()
            return False

    bind_conn.unbind()
    return True
