from perseus.datamanager import DatabaseManager, UserSetting
from perseus.logger import production_logger
from perseus.frontend_form import FrontendFormElement


def add_user_setting(
    setting_id: str, name: str, form_element: FrontendFormElement
) -> bool:
    """
    Adds a setting to the settings page.

    :param setting_id: The id of the new setting
    :type setting_id: str
    :param name: The name of the new setting
    :type name: str
    :param form_element: THe input element that will be displayed on the frontend
    :type form_element: FrontendFormElement
    :return:
    """
    # pylint: disable=W0212
    db_manager = DatabaseManager()
    all_settings = db_manager.get_items(UserSetting)
    if all_settings is None:
        production_logger.error(
            "Cannot add setting '%s' with id '%s' - Database Error", name, setting_id
        )
    else:
        new_setting = UserSetting(
            setting_id=setting_id,
            name=name,
            form_element=form_element,
        )
        for item in all_settings:
            if item.setting_id == setting_id:
                new_setting._id = item.db_id
        oid = db_manager.add_item(new_setting)
        if oid is None:
            production_logger.error(
                "Cannot add setting '%s' with id '%s' - Database Error",
                name,
                setting_id,
            )
        else:
            return True
    return False
