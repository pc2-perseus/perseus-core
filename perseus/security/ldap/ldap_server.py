import ldap3
from ssl import CERT_NONE

from perseus.config import (
    LDAP_SERVER_URI,
    LDAP_SSL_SKIP_VERIFY,
    LDAP_USE_SSL,
    LDAP_CONNECTION_TIMEOUT,
)
from perseus.logger import development_logger


def ldap_server() -> ldap3.Server:
    """
    Returns an instance of ldap3.Server

    :return:
    """

    if LDAP_SERVER_URI is None:
        development_logger.error(
            "Could not create LDAP Server object. Missing LDAP_SERVER_URI environment variable!"
        )
        raise RuntimeError(
            "Could not create LDAP Server object. Missing LDAP_SERVER_URI environment variable!"
        )

    tls = None
    if LDAP_SSL_SKIP_VERIFY is True:
        tls = ldap3.Tls(validate=CERT_NONE)

    return ldap3.Server(
        host=LDAP_SERVER_URI,
        tls=tls,
        use_ssl=LDAP_USE_SSL,
        get_info=ldap3.ALL,
        connect_timeout=LDAP_CONNECTION_TIMEOUT,
    )
