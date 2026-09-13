import re
from dataclasses import fields
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Final

from simpleeval import EvalWithCompoundTypes, NameNotDefined

from perseus.datamanager import (
    DatabaseManager,
    Job,
    JobState,
    Project,
    Resource,
    ResourceUsage,
    ResourceValue,
)

# Why ConditionContext exists
# A stored condition is just a string: "get_usage_total('core-h') > 1000". That string is meaningless on its own.
# To evaluate it you need to answer: what is core-h's usage — for which project? now — at which instant? get_jobs — reading from where?
# ConditionContext is that missing half. It's the runtime environment for one evaluation: this project, this moment, this database.

# Names that are resolved from the context instead of from a Project attribute.
SPECIAL_NAMES: Final[frozenset[str]] = frozenset(
    {"now", "current_states", "project", "JobState"}
)

# Every Project attribute is directly usable inside a condition expression.
PROJECT_FIELD_NAMES: Final[frozenset[str]] = frozenset(
    field.name for field in fields(Project) if not field.name.startswith("_")
)

# Functions that do not need the evaluated project and can be shared.
STATIC_FUNCTIONS: Final[dict[str, Callable]] = {}

# Functions that are bound to a ConditionContext instance. The names have to
# match the corresponding method names of ConditionContext.
CONTEXT_FUNCTION_NAMES: Final[frozenset[str]] = frozenset(
    {
        "get_item",
        "get_jobs",
        "get_usage_total",
        "get_usage_current_phase",
        "get_used_contingent_total",
        "get_used_contingent_current_phase",
    }
)

_MISSING: Final[object] = object()


def matches(value: Any, pattern: str) -> bool:
    """
    Checks whether a regular expression is found inside a value.

    :param value: The value to search in, converted to a string beforehand
    :type value: Any
    :param pattern: The regular expression to search for
    :type pattern: str
    :return: True if the pattern was found, False otherwise
    :rtype: bool
    """
    if value is None:
        return False
    return re.search(pattern, str(value)) is not None


def _attribute(item: Any, key: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def _matches_criteria(item: Any, criteria: dict[str, Any]) -> bool:
    return all(
        _attribute(item, key, _MISSING) == value for key, value in criteria.items()
    )


STATIC_FUNCTIONS.update(
    {
        "min": min,
        "max": max,
        "len": len,
        "abs": abs,
        "sum": sum,
        "sorted": sorted,
        "int": int,
        "float": float,
        "str": str,
        "round": round,
        "any": any,
        "all": all,
        "timedelta": timedelta,
        "datetime": datetime,
        "matches": matches,
    }
)

CONDITION_FUNCTION_NAMES: Final[frozenset[str]] = (
    frozenset(STATIC_FUNCTIONS) | CONTEXT_FUNCTION_NAMES
)

# Every name a condition expression may reference. Used to reject unknown names
# when a WorkflowCondition is created instead of when it is evaluated.
ALLOWED_NAMES: Final[frozenset[str]] = (
    PROJECT_FIELD_NAMES | SPECIAL_NAMES | CONDITION_FUNCTION_NAMES
)


class ConditionContext:
    """
    The evaluation context a WorkflowCondition expression is evaluated against.

    The context provides the names (all Project attributes plus "now",
    "current_states" and "project") and the functions available inside an
    expression. Database items are loaded lazily and cached, so evaluating a
    whole list of conditions costs at most one query per collection.

    "now" is frozen when the context is created, so every condition belonging
    to the same workflow check sees the same moment in time.

    :param project: The project the conditions are evaluated against
    :type project: Project
    :param db_manager: The database manager used to load jobs, usages and
        resources. A new one is created if none is given.
    :type db_manager: DatabaseManager | None
    :param now: The moment the conditions are checked at, defaults to the
        current time
    :type now: datetime | None
    """

    def __init__(
        self,
        project: Project,
        db_manager: DatabaseManager | None = None,
        now: datetime | None = None,
    ) -> None:
        self.project = project
        self.now = now if now is not None else datetime.now(tz=timezone.utc)
        self._db_manager = db_manager if db_manager is not None else DatabaseManager()
        self._jobs: list[Job] | None = None
        self._usages: list[ResourceUsage] | None = None
        self._resources: list[Resource] | None = None
        self._children_by_parent_oid: dict[str, list[Resource]] | None = None
        self._evaluator: EvalWithCompoundTypes | None = None

    # ---- lazily loaded and cached database items ----

    @property
    def jobs(self) -> list[Job]:
        """All jobs belonging to the evaluated project."""
        if self._jobs is None:
            self._jobs = (
                self._db_manager.get_items(
                    Job, search_filter={"project_oid": str(self.project.db_id)}
                )
                or []
            )
        return self._jobs

    @property
    def usages(self) -> list[ResourceUsage]:
        """All resource usages belonging to the evaluated project."""
        if self._usages is None:
            self._usages = (
                self._db_manager.get_items(
                    ResourceUsage,
                    search_filter={"project_oid": str(self.project.db_id)},
                )
                or []
            )
        return self._usages

    @property
    def resources(self) -> list[Resource]:
        """All known resources, needed to resolve the resource hierarchy."""
        if self._resources is None:
            self._resources = self._db_manager.get_items(Resource) or []
        return self._resources

    def _resource_children(self) -> dict[str, list[Resource]]:
        # Resource.parent_oid holds the database id of the parent resource,
        # not its (business) id, so the lookup has to go through db_id.
        if self._children_by_parent_oid is None:
            self._children_by_parent_oid = {}
            for resource in self.resources:
                if resource.parent_oid is None:
                    continue
                self._children_by_parent_oid.setdefault(resource.parent_oid, []).append(
                    resource
                )
        return self._children_by_parent_oid

    def _resource_ids(self, resource_id: str) -> set[str]:
        """Returns the given resource id together with all of its descendants."""
        roots = [resource for resource in self.resources if resource.id == resource_id]
        if not roots:
            return {resource_id}

        resource_ids: set[str] = set()
        visited_oids: set[str] = set()
        stack = list(roots)
        while stack:
            current = stack.pop()
            oid = str(current.db_id)
            if oid in visited_oids:
                continue
            visited_oids.add(oid)
            resource_ids.add(current.id)
            stack.extend(self._resource_children().get(oid, []))
        return resource_ids

    def _resource_type(self, resource_id: str) -> str:
        for resource in self.resources:
            if resource.id == resource_id:
                return resource.resource_type
        return "cumulative"

    def _current_phase(self, resource_id: str) -> ResourceValue | None:
        for resource_value in self.project.granted_resources:
            if (
                resource_value.resource_id == resource_id
                and resource_value.start <= self.now <= resource_value.end
            ):
                return resource_value
        return None

    def _aggregate_usage(
        self,
        resource_id: str,
        value_of: Callable[[ResourceUsage], float | int],
        before: datetime | None = None,
        after: datetime | None = None,
        partition: str | None = None,
        priority: str | None = None,
        phase: ResourceValue | None = None,
    ) -> float | int:
        # pylint: disable=too-many-arguments
        resource_ids = self._resource_ids(resource_id)
        usages = [usage for usage in self.usages if usage.resource_id in resource_ids]

        if before is not None:
            usages = [usage for usage in usages if usage.start < before]
        if after is not None:
            usages = [usage for usage in usages if usage.end > after]
        if partition is not None:
            usages = [usage for usage in usages if usage.partition == partition]
        if priority is not None:
            usages = [usage for usage in usages if usage.priority == priority]
        if phase is not None:
            # A usage belongs to a phase if it is fully contained in it.
            usages = [
                usage
                for usage in usages
                if phase.start <= usage.start and phase.end >= usage.end
            ]

        total: float | int = 0
        for current_id in resource_ids:
            current_usages = [
                usage for usage in usages if usage.resource_id == current_id
            ]
            if not current_usages:
                continue
            if self._resource_type(current_id) == "snapshot":
                total += value_of(max(current_usages, key=lambda usage: usage.start))
            else:
                total += sum(value_of(usage) for usage in current_usages)
        return total

    # ---- functions available inside a condition expression ----

    def get_item(self, array: Any, criteria: dict[str, Any]) -> Any:
        """
        Returns the first item of an array matching all given criteria.

        Items may be dictionaries or objects. If several items match and the
        matches carry "start" and "end" values, they are considered
        phase-sensitive and the item of the current phase is preferred.

        :param array: The array to search in
        :type array: Any
        :param criteria: The keys and values an item has to match
        :type criteria: dict[str, Any]
        :return: The matching item or None if no item matches
        :rtype: Any
        """
        if array is None:
            return None

        found = [item for item in array if _matches_criteria(item, criteria)]
        if not found:
            return None

        if len(found) > 1:
            for item in found:
                start = _attribute(item, "start")
                end = _attribute(item, "end")
                if start is not None and end is not None and start <= self.now <= end:
                    return item
        return found[0]

    def get_jobs(
        self,
        cluster_id: str | None = None,
        partition: str | None = None,
        state: JobState | str | None = None,
        priority: str | None = None,
        submitted_before: datetime | None = None,
        submitted_after: datetime | None = None,
        started_before: datetime | None = None,
        started_after: datetime | None = None,
        ended_before: datetime | None = None,
        ended_after: datetime | None = None,
    ) -> list[Job]:
        """
        Returns all jobs of the evaluated project matching the given filters.

        Every filter is optional. Jobs are filtered in memory because their
        datetimes are stored as ISO strings in the database and the job list is
        shared by all conditions of a workflow.

        :param cluster_id: The id of the cluster the job ran on
        :type cluster_id: str | None
        :param partition: The partition the job ran on
        :type partition: str | None
        :param state: The state of the job, either a JobState or its value
        :type state: JobState | str | None
        :param priority: The priority id of the job
        :type priority: str | None
        :param submitted_before: Only jobs submitted before this moment
        :type submitted_before: datetime | None
        :param submitted_after: Only jobs submitted after this moment
        :type submitted_after: datetime | None
        :param started_before: Only jobs started before this moment
        :type started_before: datetime | None
        :param started_after: Only jobs started after this moment
        :type started_after: datetime | None
        :param ended_before: Only jobs ended before this moment
        :type ended_before: datetime | None
        :param ended_after: Only jobs ended after this moment
        :type ended_after: datetime | None
        :return: All matching jobs
        :rtype: list[Job]
        """
        # pylint: disable=too-many-arguments,too-many-return-statements,too-many-branches
        if state is not None and not isinstance(state, JobState):
            state = JobState(str(state))

        def keep(job: Job) -> bool:
            if cluster_id is not None and job.cluster_id != cluster_id:
                return False
            if partition is not None and job.partition != partition:
                return False
            if state is not None and job.state != state:
                return False
            if priority is not None and job.priority_id != priority:
                return False
            if submitted_before is not None and (
                job.submitted is None or job.submitted >= submitted_before
            ):
                return False
            if submitted_after is not None and (
                job.submitted is None or job.submitted <= submitted_after
            ):
                return False
            if started_before is not None and (
                job.start is None or job.start >= started_before
            ):
                return False
            if started_after is not None and (
                job.start is None or job.start <= started_after
            ):
                return False
            if ended_before is not None and (
                job.end is None or job.end >= ended_before
            ):
                return False
            if ended_after is not None and (job.end is None or job.end <= ended_after):
                return False
            return True

        return [job for job in self.jobs if keep(job)]

    def get_usage_total(
        self,
        resource_id: str,
        before: datetime | None = None,
        after: datetime | None = None,
        partition: str | None = None,
        priority: str | None = None,
    ) -> float | int:
        """
        Returns the total usage of a resource over all phases of the project.

        Cumulative resources are summed up, for snapshot resources the latest
        value is used. Child resources of the given resource are included.

        :param resource_id: The id of the resource
        :type resource_id: str
        :param before: Only usages starting before this moment
        :type before: datetime | None
        :param after: Only usages ending after this moment
        :type after: datetime | None
        :param partition: Only usages of this partition
        :type partition: str | None
        :param priority: Only usages of this priority
        :type priority: str | None
        :return: The total usage
        :rtype: float | int
        """
        return self._aggregate_usage(
            resource_id,
            lambda usage: usage.value,
            before=before,
            after=after,
            partition=partition,
            priority=priority,
        )

    def get_usage_current_phase(
        self,
        resource_id: str,
        before: datetime | None = None,
        after: datetime | None = None,
        partition: str | None = None,
        priority: str | None = None,
    ) -> float | int:
        """
        Returns the usage of a resource inside the current phase.

        A phase is the time span of a granted resource. If no granted resource
        of the project currently covers "now", 0 is returned.

        :param resource_id: The id of the resource
        :type resource_id: str
        :param before: Only usages starting before this moment
        :type before: datetime | None
        :param after: Only usages ending after this moment
        :type after: datetime | None
        :param partition: Only usages of this partition
        :type partition: str | None
        :param priority: Only usages of this priority
        :type priority: str | None
        :return: The usage inside the current phase
        :rtype: float | int
        """
        phase = self._current_phase(resource_id)
        if phase is None:
            return 0
        return self._aggregate_usage(
            resource_id,
            lambda usage: usage.value,
            before=before,
            after=after,
            partition=partition,
            priority=priority,
            phase=phase,
        )

    def get_used_contingent_total(
        self,
        resource_id: str,
        before: datetime | None = None,
        after: datetime | None = None,
        partition: str | None = None,
        priority: str | None = None,
    ) -> float | int:
        """
        Returns the total used contingent of a resource over all phases.

        Works like get_usage_total but uses ResourceUsage.total_contingent()
        instead of the plain usage value.

        :param resource_id: The id of the resource
        :type resource_id: str
        :param before: Only usages starting before this moment
        :type before: datetime | None
        :param after: Only usages ending after this moment
        :type after: datetime | None
        :param partition: Only usages of this partition
        :type partition: str | None
        :param priority: Only usages of this priority
        :type priority: str | None
        :return: The total used contingent
        :rtype: float | int
        """
        return self._aggregate_usage(
            resource_id,
            lambda usage: usage.total_contingent(),
            before=before,
            after=after,
            partition=partition,
            priority=priority,
        )

    def get_used_contingent_current_phase(
        self,
        resource_id: str,
        before: datetime | None = None,
        after: datetime | None = None,
        partition: str | None = None,
        priority: str | None = None,
    ) -> float | int:
        """
        Returns the used contingent of a resource inside the current phase.

        If no granted resource of the project currently covers "now",
        0 is returned.

        :param resource_id: The id of the resource
        :type resource_id: str
        :param before: Only usages starting before this moment
        :type before: datetime | None
        :param after: Only usages ending after this moment
        :type after: datetime | None
        :param partition: Only usages of this partition
        :type partition: str | None
        :param priority: Only usages of this priority
        :type priority: str | None
        :return: The used contingent inside the current phase
        :rtype: float | int
        """
        phase = self._current_phase(resource_id)
        if phase is None:
            return 0
        return self._aggregate_usage(
            resource_id,
            lambda usage: usage.total_contingent(),
            before=before,
            after=after,
            partition=partition,
            priority=priority,
            phase=phase,
        )

    # ---- evaluator setup ----

    def resolve_name(self, node: Any) -> Any:
        """
        Resolves a name used inside a condition expression.

        This is handed to simpleeval as a callable, so a name is only resolved
        when the expression actually references it.

        :param node: The ast.Name node to resolve
        :type node: Any
        :return: The value of the name
        :rtype: Any
        """
        name = node.id
        if name == "now":
            return self.now
        if name == "current_states":
            return self.project.state_machine.current_states()
        if name == "project":
            return self.project
        if name == "JobState":
            return JobState
        if name in PROJECT_FIELD_NAMES:
            return getattr(self.project, name)
        raise NameNotDefined(name, name)

    def build_functions(self) -> dict[str, Callable]:
        """
        Returns all functions usable inside a condition expression.

        :return: The functions by their name
        :rtype: dict[str, Callable]
        """
        functions: dict[str, Callable] = dict(STATIC_FUNCTIONS)
        for name in CONTEXT_FUNCTION_NAMES:
            functions[name] = getattr(self, name)
        return functions

    @property
    def evaluator(self) -> EvalWithCompoundTypes:
        """The simpleeval evaluator used to evaluate the conditions."""
        if self._evaluator is None:
            self._evaluator = EvalWithCompoundTypes(
                names=self.resolve_name, functions=self.build_functions()
            )
        return self._evaluator
