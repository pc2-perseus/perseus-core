# pylint: disable=W0105
from os import getenv
from os.path import abspath, dirname

"""
Owner account
"""
FIRST_OWNER: str = getenv("FIRST_OWNER", "")

"""
DEMO
"""
DEMO: bool = getenv("DEMO", "False").lower() in [
    "true",
    "1",
]  # Will create mockup data and enable demo mode

DEMO_REDUCED_MOCK_DATA: bool = getenv("DEMO_REDUCED_MOCK_DATA", "False").lower() in [
    "true",
    "1",
]  # create fewer mock data in demo mode

"""
Frontend configuration
"""
FRONTEND_URL: str = getenv(
    "FRONTEND_URL", "http://localhost:5173"
)  # Origin of the frontend
CROSS_SITE_COOKIES: bool = getenv("CROSS_SITE_COOKIES", "False").lower() in [
    "true",
    "1",
]  # Set to True if frontend and core are served on different origins

"""
Andromeda configuration
"""
ANDROMEDA_URL: str | None = getenv(
    "ANDROMEDA_URL", None
)  # Origin of the andromeda frontend

"""
MongoDB configuration
"""

MONGODB_URI: str = getenv(
    "MONGODB_URI", "mongodb://localhost:27017/"
)  # where to connect to the MongoDB instance
MONGODB_DATABASE_NAME: str = getenv(
    "MONGODB_DATABASE_NAME", "perseus"
)  # database name for all items except files
MONGODB_DATABASE_GRID_FS_NAME: str = getenv(
    "MONGODB_DATABASE_GRID_FS_NAME", "perseus-files"
)  # database name for placing files


"""
Routing configuration
"""
PERSEUS_PATH_PREFIX: str = getenv("PERSEUS_PATH_PREFIX", "")

ACCESS_WITHOUT_AUTHORIZATION: list[str] = [
    "/openapi.json",
    "/public-key",
    "/docs",
    "/service/ResourceManager/all",
    "/service/AffiliationManager/affiliations",
    "/service/FrontendConfigurationManager/config",
    "/frontend-configuration/allowed-icons",
    "/service/Andromeda/project-overview",
    "/service/Andromeda/project-overview/*",
]  # access to requests at these paths will be granted without authorization
# Note that requests to /login are added automatically


"""
LDAP configuration

This part of the configuration requires knowledge of the LDAP server structure of your institution.
Please be sure to also read the PERSEUS documentation in case you need some help.
"""

# complete URI with format: scheme://hostname(:port)
LDAP_SERVER_URI: str | None = getenv("LDAP_SERVER_URI", None)
# example: ldaps://ldapd.my-university.de

LDAP_USE_SSL: bool = getenv("LDAP_USE_SSL", True)

# LDAP connection and receive timeout in seconds
LDAP_CONNECTION_TIMEOUT: int = int(getenv("LDAP_CONNECTION_TIMEOUT", "5"))
LDAP_RECEIVE_TIMEOUT: int = int(getenv("LDAP_RECEIVE_TIMEOUT", "10"))

# The base DN of LDAP, from where all users and groups can be reached
LDAP_BASE_DN: str | None = getenv("LDAP_BASE_DN", None)

# The LDAP_BIND_USER_DN user must have permissions to do searches in the LDAP directory.
LDAP_BIND_USER_DN: str | None = getenv("LDAP_BIND_USER_DN", None)
LDAP_BIND_PASSWORD: str | None = getenv("LDAP_BIND_PASSWORD", None)
# example user DN: uid=perseussysuser,cn=sysuser,dc=my-university,dc=de

LDAP_ALLOWED_GROUPS: list[str] = (
    getenv("LDAP_ALLOWED_GROUPS", "").split()
    if getenv("LDAP_ALLOWED_GROUPS", "")
    else []
)

# User search filter - {username} will be replaced with the user's username
LDAP_USER_FILTER: str = getenv(
    "LDAP_USER_FILTER", "(&(objectClass=person)(uid={username}))"
)

LDAP_USER_ATTRIBUTE: str = getenv("LDAP_USER_ATTRIBUTE", "uid")

LDAP_USER_EMAIL_ATTRIBUTE: str = getenv("LDAP_USER_EMAIL_ATTRIBUTE", "mail")
LDAP_USER_FULL_NAME_ATTRIBUTE: str = getenv(
    "LDAP_USER_FULL_NAME_ATTRIBUTE", "displayName"
)
LDAP_USER_GROUPS_ATTRIBUTE: str = getenv("LDAP_USER_GROUPS_ATTRIBUTE", "memberOf")

# warning: Probaly only for use as a development instance
LDAP_SSL_SKIP_VERIFY: bool = getenv("LDAP_SSL_SKIP_VERIFY", "False").lower() in [
    "true",
    "1",
]

"""
Email configuration
"""
SMTP_SERVER: str = getenv("SMTP_SERVER", "localhost")
SMTP_SERVER_PORT: int = int(getenv("SMTP_SERVER_PORT", "587"))

SMTP_USE_TLS: bool = getenv("SMTP_USE_TLS", "True").lower() in ["true", "1"]
SMTP_AUTH: bool = getenv("SMTP_AUTH", "True").lower() in ["true", "1"]
SMTP_USER: str | None = getenv("SMTP_USER", None)
SMTP_PASSWORD: str | None = getenv("SMTP_PASSWORD", None)

EMAIL_ADDRESS: str | None = getenv("EMAIL_ADDRESS", None)

EMAIL_REPLY_TO: str | None = getenv("EMAIL_REPLY_TO", "").strip() or None

CENTER_NAME: str = getenv("CENTER_NAME", "")

CENTER_ABBREVIATION: str = getenv("CENTER_ABBREVIATION", "")

CENTER_LOGO_URL: str = getenv(
    "CENTER_LOGO_URL",
    f"{ANDROMEDA_URL if ANDROMEDA_URL is not None else ''}/icon_long.png",
)


"""
DATA PRIVACY CONFIGURATION
"""
# If person objects should be deleted from the database if they are not connected to a project anymore
DELETE_UNASSIGNED_PERSONS: bool = getenv(
    "DELETE_UNASSIGNED_PERSONS", "True"
).lower() in ["true", "1"]

# Grace period for created person objects so that they will be deleted after this amount of days after creation (earliest)
DELETE_UNASSIGNED_PERSONS_CREATION_GRACE_PERIOD: int = int(
    getenv("DELETE_UNASSIGNED_PERSONS_CREATION_GRACE_PERIOD", "366")
)

# After this amount of days, PERSEUS will delete old logs
LOGS_STORE_PERIOD: int = int(getenv("LOGS_STORE_PERIOD", "90"))

"""
BACKUP CONFIGURATION
"""
CREATE_BACKUPS: bool = getenv("CREATE_BACKUPS", "True").lower() in ["true", "1"]
RESTORE_BACKUPS: bool = getenv("RESTORE_BACKUPS", "False").lower() in ["true", "1"]
PERSEUS_BACKUP_RESTORE_ID: str | None = getenv("PERSEUS_BACKUP_RESTORE_ID", None)


BACKUP_PATH: str = getenv("BACKUP_PATH", f"{dirname(abspath(__file__))}/backups")

BACKUP_KEEP_DAILY: int = int(getenv("BACKUP_KEEP_DAILY", "7"))
BACKUP_KEEP_WEEKLY: int = int(getenv("BACKUP_KEEP_WEEKLY", "8"))
BACKUP_KEEP_MONTHLY: int = int(getenv("BACKUP_KEEP_MONTHLY", "12"))

"""
NOTIFICATIONS CONFIGURATION
"""
SEND_NOTIFICATION_EXPIRING_TOKEN_DAYS = int(
    getenv("SEND_NOTIFICATION_EXPIRING_TOKEN_DAYS", "14")
)

"""
PROJECT WORKFLOW EXECUTION
"""
WORKFLOW_ENGINE_ENABLED: bool = getenv("WORKFLOW_ENGINE_ENABLED", "True").lower() in [
    "true",
    "1",
]

# How far back the engine may look for missed trigger occurrences after
# downtime, in seconds. Anything older than this is treated as skipped.
WORKFLOW_CATCHUP_MAX_SECONDS: int = int(
    getenv("WORKFLOW_CATCHUP_MAX_SECONDS", str(24 * 60 * 60))
)
