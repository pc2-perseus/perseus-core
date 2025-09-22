from dataclasses import fields


def kwargs_by_dataclass(cls, **kwargs) -> dict:
    """
    Removes keys from a kwargs dictionary so that it can be used as keyword argument dictionary of a certain dataclass.

    :param cls: The dataclass which will be initiated
    :param kwargs: The kwargs dictionary
    :return: The kwargs dictionary without unnecessary keys
    :rtype: dict
    """
    attributes = {attribute.name for attribute in fields(cls) if attribute.init}
    return {key: value for key, value in kwargs.items() if key in attributes}
