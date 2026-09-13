from dataclasses import dataclass
from calendar import monthrange
from datetime import datetime, timedelta
from typing import Any, ClassVar, Literal

from perseus.datamanager.ProjectWorkflow.Trigger.WorkflowTrigger import (
    TriggerFiring,
    TriggerPollContext,
    WorkflowTrigger,
    WorkflowTriggerPayload,
    WorkflowTriggerResponse,
)


@dataclass(kw_only=True)
class WorkflowTriggerTime(WorkflowTrigger):
    """
    A time-based workflow trigger.

    A user can use placeholders like "@hourly", "@daily" or "@weekly". PERSEUS
    will then look which times are not yet "crowded" and will replace the
    placeholder with a real cron expression.

    :param cron_schedule_expression: A cron schedule expression
        (for example "0 * * * *" for hourly at minute 0)
    :type cron_schedule_expression: str
    """

    TYPE: ClassVar[str] = "time"

    cron_schedule_expression: str

    # (minimum, maximum) per field: minute, hour, day of month, month, day of week
    _FIELD_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 6))

    def poll(self, context: TriggerPollContext) -> list[TriggerFiring]:
        """
        Returns a firing if the cron schedule matched any minute in the
        window `(context.since, context.now]`.

        Supports the standard five cron fields (minute, hour, day of month,
        month, day of week) with "*", "*/n", comma-separated lists and plain
        numbers. Day of week follows the cron convention (0 = Sunday). All
        datetimes are evaluated as given by the caller, which must supply
        timezone-aware UTC datetimes.

        Several matching minutes within the window collapse into a single
        firing, at the latest matching minute - this is what lets a workflow
        catch up after downtime without running once per missed minute.

        :param context: The window to look for matching minutes in
        :type context: TriggerPollContext
        :return: A list with one firing if the schedule matched, else empty
        :rtype: list[TriggerFiring]
        """
        fields = self.cron_schedule_expression.split()
        if len(fields) != 5:
            return []

        # `since` is exclusive and `now` is inclusive, so the first minute to
        # check is one past `since`, and the last is `now` itself.
        minute = WorkflowTriggerTime._floor_to_minute(context.since) + timedelta(
            minutes=1
        )
        end = WorkflowTriggerTime._floor_to_minute(context.now)

        latest_match: datetime | None = None
        while minute <= end:
            if WorkflowTriggerTime._matches_minute(fields, minute):
                latest_match = minute
            minute += timedelta(minutes=1)

        if latest_match is None:
            return []
        return [TriggerFiring(occurred=latest_match)]

    @staticmethod
    def _floor_to_minute(value: datetime) -> datetime:
        # rounds/floors the datetime to the full minute
        return value.replace(second=0, microsecond=0)

    @staticmethod
    def _matches_minute(fields: list[str], minute: datetime) -> bool:
        # cron counts days of week from Sunday (0), Python from Monday (0)
        cron_weekday = (minute.weekday() + 1) % 7
        values = [minute.minute, minute.hour, minute.day, minute.month, cron_weekday]
        return all(
            WorkflowTriggerTime._cron_field_matches(field, value, minimum)
            for field, value, (minimum, _) in zip(
                fields, values, WorkflowTriggerTime._FIELD_RANGES
            )
        )

    @staticmethod
    def _cron_field_matches(field: str, value: int, minimum: int) -> bool:
        for part in field.split(","):
            if part == "*":
                return True
            if part.startswith("*/") and part[2:].isdigit():
                step = int(part[2:])
                if step > 0 and value % step == 0:
                    return True
            elif part.isdigit() and int(part) == value:
                return True
        return False

    def get_response(self) -> WorkflowTriggerResponse:
        return WorkflowTriggerTimeResponse(
            id=self._id.__str__(),
            cron_schedule_expression=self.cron_schedule_expression,
        )

    @classmethod
    def validate_payload(cls, payload: dict[str, Any]) -> list[str]:
        expression = payload["cron_schedule_expression"]
        fields = expression.split()
        if len(fields) != 5:
            return ["Workflow trigger cron expression must contain five fields"]

        for index, (field, (minimum, maximum)) in enumerate(
            zip(fields, WorkflowTriggerTime._FIELD_RANGES)
        ):
            for part in field.split(","):
                if part == "*":
                    continue
                if part.startswith("*/"):
                    step = part[2:]
                    if not step.isdigit() or int(step) == 0:
                        return [
                            f"Workflow trigger cron field {index + 1} has an invalid step"
                        ]
                    continue
                if not part.isdigit() or not minimum <= int(part) <= maximum:
                    return [
                        f"Workflow trigger cron field {index + 1} has an invalid value"
                    ]
        return []

    @classmethod
    def schedules_overlap(cls, first: str, second: str) -> bool:
        """
        Return whether two valid cron expressions can fire together.

        Each cron field is expanded into the concrete values it accepts. If
        any field has no values in common, the schedules cannot overlap. The
        remaining date fields are checked against real calendar dates below.
        """
        first_fields = first.split()
        second_fields = second.split()
        intersections = [
            cls._field_values(left, bounds) & cls._field_values(right, bounds)
            for left, right, bounds in zip(
                first_fields, second_fields, cls._FIELD_RANGES
            )
        ]
        if any(not values for values in intersections):
            return False

        # Minute and hour are independent. Calendar fields are not: a day may
        # not exist in a selected month, and weekdays depend on the year. The
        # Gregorian calendar repeats every 400 years, so this bounded search
        # proves whether the calendar intersections can coincide.
        _, _, days, months, weekdays = intersections
        for year in range(2000, 2400):
            for month in months:
                last_day = monthrange(year, month)[1]
                for day in days:
                    if day <= last_day:
                        cron_weekday = (datetime(year, month, day).weekday() + 1) % 7
                        if cron_weekday in weekdays:
                            return True
        return False

    @staticmethod
    def _field_values(field: str, bounds: tuple[int, int]) -> set[int]:
        """Expand ``*``, ``*/n``, lists, and numbers to accepted values."""
        minimum, maximum = bounds
        values: set[int] = set()
        for part in field.split(","):
            if part == "*":
                values.update(range(minimum, maximum + 1))
            elif part.startswith("*/"):
                step = int(part[2:])
                values.update(
                    value for value in range(minimum, maximum + 1) if value % step == 0
                )
            else:
                values.add(int(part))
        return values


class WorkflowTriggerTimePayload(WorkflowTriggerPayload):
    type: Literal["time"] = "time"
    cron_schedule_expression: str


class WorkflowTriggerTimeResponse(WorkflowTriggerTimePayload, WorkflowTriggerResponse):
    pass
