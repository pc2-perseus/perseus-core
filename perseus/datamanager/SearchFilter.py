from dataclasses import dataclass, field


from perseus.datamanager.DatabaseItem import DatabaseItem


@dataclass(kw_only=True)
class SearchFilter(DatabaseItem):
    """
    This class represents a search filter, used by the project search.

    :param filter_id: The id of the filter element
    :type filter_id: str
    :param name: The displayed name of the filter
    :type name: str
    :param options: Available options for the filter
    :type options: bool
    """

    filter_id: str
    name: str
    options: list[dict[str, str | int | float | bool]] = field(default_factory=list)
