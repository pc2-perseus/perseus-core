from datetime import datetime, timezone


def ensure_utc(value: datetime | None) -> datetime | None:
    """
    Coerces a datetime to timezone-aware UTC, treating a naive value as
    already being UTC.

    MongoDB itself always returns timezone-aware datetimes, but several
    ProjectWorkflow-adjacent classes (`Project`, `WorkflowSubscription`)
    serialize datetimes as plain ISO strings and may load them back naive.
    The engine works exclusively in aware UTC, so every datetime taken from
    those sources is passed through here at the boundary before comparison.

    :param value: The datetime to coerce, or None
    :type value: datetime | None
    :return: The timezone-aware, UTC equivalent, or None if `value` is None
    :rtype: datetime | None
    """
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
