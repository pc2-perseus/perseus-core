from dataclasses import dataclass, field

from .DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class Role(DatabaseItem):
    """
    This class represents a role used by PERSEUS to identify the permissions a user has.

    :param name: The name of the role
    :type name: str
    :param groups: All users in these LDAP groups will automatically be assigned to this role
    :type groups: list[str]
    :param groups: All these LDAP users will automatically be assigned to this role
    :type groups: list[str]

    """

    name: str
    groups: list[str] = field(default_factory=list)
    users: list[str] = field(default_factory=list)
    _permissions: list[tuple[str, str]] = field(default_factory=list)

    @property
    def permissions(self) -> list[tuple[str, str]]:
        # pylint: disable=C0116
        return self._permissions

    def add_permission(self, http_method: str, endpoint: str):
        """
        Adds a permission to the role.

        :param http_method: Allowed HTTP method
        :param endpoint: Allowed endpoint
        """
        if (http_method, endpoint) not in self._permissions:
            self._permissions.append((http_method, endpoint))

    def remove_permission(self, http_method: str, endpoint: str):
        """
        Removes a permission from the role

        :param http_method: HTTP method to be removed
        :param endpoint: Endpoint to be removed
        """
        self._permissions.remove((http_method, endpoint))

    @classmethod
    def load(cls, **kwargs) -> "Role":
        kwargs["_permissions"] = [
            (permission[0], permission[1]) for permission in kwargs["_permissions"]
        ]
        return Role(**kwargs)
