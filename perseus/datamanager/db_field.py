from dataclasses import MISSING, field
from typing import Any


def db_field(
    *,
    unique: bool = False,
    index: bool = False,
    text_index: bool = False,
    sparse: bool = False,
    default: Any = MISSING,
    default_factory: Any = MISSING,
) -> Any:
    """
    Helper function to create a dataclass field with database metadata.

    :param unique: Whether this field should have a unique index
    :type unique: bool
    :param index: Whether this field should be indexed
    :type index: bool
    :param text_index: Whether this field should be included in the MongoDB text index
    :type text_index: bool
    :param sparse: Whether this field should have a sparse index
    :type sparse: bool
    :param default: Default value for the field
    :param default_factory: Factory function for default value
    :return: A dataclass field with db metadata
    """
    metadata = {"db": {}}

    if unique:
        metadata["db"]["unique"] = True
    if index:
        metadata["db"]["index"] = True
    if text_index:
        metadata["db"]["text_index"] = True
    if sparse:
        metadata["db"]["sparse"] = True

    # Only include metadata if at least one db flag is set
    if not metadata["db"]:
        metadata = {}

    if default_factory is not MISSING:
        return field(default_factory=default_factory, metadata=metadata)
    elif default is not MISSING:
        return field(default=default, metadata=metadata)
    else:
        return field(metadata=metadata)
