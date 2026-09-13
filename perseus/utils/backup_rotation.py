import os
import typing
from datetime import date, datetime, timedelta, timezone

from perseus.logger import development_logger, production_logger

BACKUP_SUFFIXES = (".archive.gz", ".tar")


def _backup_id(filename: str) -> str | None:
    """Returns the backup id of an archive, or None if it is not one."""
    for suffix in BACKUP_SUFFIXES:
        if filename.endswith(suffix):
            return filename[: -len(suffix)]
    return None


def _as_utc(moment: datetime) -> datetime:
    """Reads a timestamp without an offset as UTC, so that all of them compare."""
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def backup_created_at(backup_id: str) -> datetime | None:
    """
    Reads the time code a backup id consists of.

    :param backup_id: The id of a backup
    :type backup_id: str
    :return: When the backup was created, or None if the id is not a time code
    :rtype: datetime | None
    """
    try:
        return _as_utc(datetime.fromisoformat(backup_id.replace("_", ":")))
    except ValueError:
        return None


def _retention_rules(
    today: date, keep_daily: int, keep_weekly: int, keep_monthly: int
) -> list[tuple[date, typing.Callable, bool]]:
    """
    Builds the GFS rules that apply on a given day.

    Every rule is the first day it still covers, how the period of a day is
    recognised and whether the newest or the oldest backup of a period is kept.

    :param today: The day the rules are applied on
    :type today: date
    :param keep_daily: Number of days to keep a daily backup for
    :type keep_daily: int
    :param keep_weekly: Number of ISO weeks to keep a weekly backup for
    :type keep_weekly: int
    :param keep_monthly: Number of months to keep a monthly backup for
    :type keep_monthly: int
    :return: The rules that keep at least one backup
    :rtype: list[tuple[date, typing.Callable, bool]]
    """
    rules = []

    if keep_daily > 0:
        rules.append((today - timedelta(days=keep_daily - 1), lambda day: day, True))

    if keep_weekly > 0:
        this_week = today - timedelta(days=today.weekday())
        rules.append(
            (
                this_week - timedelta(weeks=keep_weekly - 1),
                lambda day: day.isocalendar()[:2],
                False,
            )
        )

    if keep_monthly > 0:
        # in this arithmetic month 0 is December of the previous year
        month = today.month - keep_monthly
        rules.append(
            (
                date(today.year + month // 12, month % 12 + 1, 1),
                lambda day: (day.year, day.month),
                False,
            )
        )

    return rules


def select_backups_to_keep(
    backups: dict[str, datetime],
    keep_daily: int,
    keep_weekly: int,
    keep_monthly: int,
    now: datetime | None = None,
) -> set[str]:
    """
    Applies the GFS (grandfather, father, son) retention rules to a list of backups.

    Every rule covers a fixed window of calendar periods that ends today - the
    last `keep_daily` days, the last `keep_weekly` ISO weeks and the last
    `keep_monthly` months. A period without a backup stays empty instead of
    moving the window further into the past. Of every day the newest backup is
    kept, of every week and month the oldest one that exists - which is not
    necessarily the one of its first day, since that day may have no backup.

    :param backups: The ids of all available backups with their creation time
    :type backups: dict[str, datetime]
    :param keep_daily: Number of days to keep a daily backup for
    :type keep_daily: int
    :param keep_weekly: Number of ISO weeks to keep a weekly backup for
    :type keep_weekly: int
    :param keep_monthly: Number of months to keep a monthly backup for
    :type keep_monthly: int
    :param now: The moment the rules are applied at, defaults to the current one
    :type now: datetime | None
    :return: The ids of the backups to keep
    :rtype: set[str]
    """
    today = _as_utc(now or datetime.now(tz=timezone.utc)).date()
    created_at = {backup_id: _as_utc(moment) for backup_id, moment in backups.items()}

    keep = set()
    for first_day, period_of, keep_newest in _retention_rules(
        today, keep_daily, keep_weekly, keep_monthly
    ):
        periods: dict = {}
        for backup_id, moment in created_at.items():
            if moment.date() >= first_day:
                periods.setdefault(period_of(moment.date()), []).append(
                    (moment, backup_id)
                )
        for backups_of_period in periods.values():
            backups_of_period.sort()  # oldest first
            keep.add(backups_of_period[-1 if keep_newest else 0][1])

    return keep


def rotate_backups(
    directory: str,
    keep_daily: int,
    keep_weekly: int,
    keep_monthly: int,
    now: datetime | None = None,
) -> list[str]:
    """
    Deletes all backups in a directory that are not covered by the GFS retention rules.

    :param directory: The directory the backups are stored in
    :type directory: str
    :param keep_daily: Number of days to keep a daily backup for
    :type keep_daily: int
    :param keep_weekly: Number of ISO weeks to keep a weekly backup for
    :type keep_weekly: int
    :param keep_monthly: Number of months to keep a monthly backup for
    :type keep_monthly: int
    :param now: The moment the rules are applied at, defaults to the current one
    :type now: datetime | None
    :return: The names of the deleted files
    :rtype: list[str]
    """
    # pylint: disable=W0718
    if not os.path.isdir(directory):
        production_logger.warning(
            "Cannot rotate backups - '%s' is not a directory", directory
        )
        return []

    # a backup can exist as .archive.gz and as .tar - the format before the
    # switch to mongodump - so one id maps to a list of files that share its fate
    archives: dict[str, list[str]] = {}
    for entry in os.listdir(directory):
        backup_id = _backup_id(entry)
        if backup_id is not None and os.path.isfile(f"{directory}/{entry}"):
            archives.setdefault(backup_id, []).append(entry)

    now = now or datetime.now(tz=timezone.utc)
    created_at: dict[str, datetime] = {}
    undated: dict[str, datetime] = {}
    for backup_id, filenames in archives.items():
        moment = backup_created_at(backup_id)
        if moment is not None:
            created_at[backup_id] = moment
        else:
            # an id that is not a time code - a backup someone made by hand,
            # for example - names no period, so the file itself dates it
            undated[backup_id] = datetime.fromtimestamp(
                max(os.path.getmtime(f"{directory}/{name}") for name in filenames),
                tz=timezone.utc,
            )

    keep = select_backups_to_keep(
        created_at, keep_daily, keep_weekly, keep_monthly, now
    )
    # the backups without a time code run through the same rules, so that they
    # age out of the windows period by period instead of piling up in them.
    # They are rotated as a second set of their own, so that a backup made by
    # hand neither takes the slot of a scheduled one nor is taken by it
    keep |= select_backups_to_keep(undated, keep_daily, keep_weekly, keep_monthly, now)

    deleted = []
    for backup_id, filenames in archives.items():
        if backup_id in keep:
            continue
        for filename in filenames:
            try:
                os.remove(f"{directory}/{filename}")
                production_logger.info("Deleted backup %s", filename)
                deleted.append(filename)
            except Exception:
                production_logger.warning("Cannot delete backup '%s'", filename)
                development_logger.warning(
                    "Cannot delete backup '%s'", filename, exc_info=True
                )

    return deleted
