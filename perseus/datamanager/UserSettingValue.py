from dataclasses import dataclass

from perseus.datamanager.DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class UserSettingValue(DatabaseItem):
    """
    This class represents the value of a certain setting for a certain user.

    :param setting_id: The id of the setting
    :type setting_id: str
    :param user: The user
    :type user: str
    :param value: The value
    :type value: str
    """

    setting_id: str
    user: str
    value: str | float | int | bool | None = None
