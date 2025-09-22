# pylint: disable=R0903
from datetime import datetime, timezone


class Event:
    """
    This class holds information about an event that has been fired by a state inside a
    :class:`perseus.state_machine.StateMachine`.

    :param state_id: The id of the state
    :type state_id: str
    :param value: A list of values that was sent with the event (or None if no value was sent)
    :type value: list[str] | None
    :param comment: An optional human-readable comment
    :type comment: str | None
    :param by: Who triggered the event
    :type by: str | None
    """

    state_id: str
    value: list[str] | None
    comment: str | None
    by: str | None
    occurred: str
    state_overwrite: list[str] | None

    def __init__(
        self,
        state_id: str,
        value: str | list[str] | None = None,
        comment: str | None = None,
        by: str | None = None,
        occurred: str | datetime | None = None,
        state_overwrite: list[str] | None = None,
    ):
        """
        Constructor method

        :param state_id: The id of the state
        :type state_id: str
        :param value: None, one or more values that were sent with the event
        :type value: str | list[str] | None
        """
        # pylint: disable=R0913,R0917
        self.state_id = state_id
        if isinstance(value, str):
            self.value = [value]
        else:
            self.value = value
        self.comment = comment
        self.by = by
        if occurred is None:
            self.occurred = datetime.now(tz=timezone.utc).isoformat()
        elif isinstance(occurred, datetime):
            self.occurred = occurred.isoformat()
        elif isinstance(occurred, str):
            self.occurred = occurred
        self.state_overwrite = state_overwrite
