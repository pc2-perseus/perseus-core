import threading
from datetime import datetime, timedelta, timezone

from perseus.config import WORKFLOW_CATCHUP_MAX_SECONDS
from perseus.datamanager import DatabaseManager, PersistentServiceStorage, Project
from perseus.datamanager.ProjectWorkflow import (
    Workflow,
    WorkflowEvent,
    WorkflowExecution,
    WorkflowSubscription,
)
from perseus.datamanager.ProjectWorkflow.Trigger import (
    TriggerFiring,
    TriggerPollContext,
)
from perseus.logger import development_logger
from perseus.services.project_workflow.engine.listener import WorkflowEventListener
from perseus.services.project_workflow.engine.timezones import ensure_utc
from perseus.services.project_workflow.execution.base import WorkflowExecutionProvider
from perseus.services.project_workflow.subscription.base import (
    WorkflowSubscriptionProvider,
)
from perseus.services.project_workflow.workflow.base import WorkflowProvider

# Keyed the same way BaseService keys PersistentServiceStorage, but the
# engine is deliberately not a BaseService (see initialize_workflow_engine).
_PERSISTENT_STORAGE_SERVICE_ID = "ProjectWorkflowEngine"


class WorkflowEngine:
    """
    Runs every subscribed workflow once per tick.

    A tick is meant to be triggered once a minute by a cronjob (see
    `initialize_workflow_engine`). Each tick asks every workflow's triggers
    what fired since the previous tick, checks the gating rules in
    `_is_due`, and runs the actions of every workflow/project pair that
    passes - writing a `WorkflowExecution` row for each run.
    """

    def __init__(
        self,
        db_manager: DatabaseManager,
        workflow_provider: WorkflowProvider,
        subscription_provider: WorkflowSubscriptionProvider,
        execution_provider: WorkflowExecutionProvider,
        listener: WorkflowEventListener,
    ):
        self._db_manager = db_manager
        self._workflow_provider = workflow_provider
        self._subscription_provider = subscription_provider
        self._execution_provider = execution_provider
        self._listener = listener
        self._lock = threading.Lock()

    def tick(self, now: datetime | None = None) -> None:
        """
        Runs one engine tick.

        If a previous tick is still running (e.g. a slow action blocked past
        the one-minute interval), this tick is skipped - the next tick's
        `since` boundary still covers the full gap, so nothing is lost.

        :param now: The moment this tick considers "now". Defaults to the
            current time; overridable so callers do not depend on real time.
        :type now: datetime | None
        """

        development_logger.debug("Project workflow engine tick")

        # we use the lock mechanism to only run if the previous tick was done
        if not self._lock.acquire(blocking=False):
            development_logger.warning(
                "Project workflow engine tick is still running, skipping this tick"
            )
            return
        try:
            self._run_tick(now if now is not None else datetime.now(timezone.utc))
        finally:
            self._lock.release()

    def _run_tick(self, now: datetime) -> None:
        # On the very first tick ever (no persisted last_tick yet), fall
        # back to a normal one-tick-wide window instead of `now` itself -
        # otherwise `since == now` would give every trigger an empty window
        # to look at, silently skipping the very moment the engine started.
        since = max(
            self._last_tick() or (now - timedelta(minutes=1)),
            now - timedelta(seconds=WORKFLOW_CATCHUP_MAX_SECONDS),
        )

        # sync the listener so that new events are added or old ones are deleted
        self._listener.sync()

        # Snapshot of events fired *before* this tick started. This is taken
        # before any workflow runs below, so an action that fires an event
        # during this same tick is never seen by this tick's own poll() -
        # it lands as a new, unconsumed WorkflowEvent and only reaches its
        # trigger on the *next* tick. That one-tick delay is what stops a
        # chain of workflows from cascading into an infinite loop within a
        # single tick.
        pending_events, events_by_name = self._drain_events(now)

        context = TriggerPollContext(since=since, now=now, events=events_by_name)

        # get all workflows and check if one should run
        for workflow in self._workflow_provider.get_all_workflows():
            # Triggers are OR'd: collect every firing from every trigger, but
            # below each subscription is only processed once per tick no
            # matter how many triggers (or firings) matched.
            firings = [
                firing
                for trigger in workflow.triggers
                for firing in trigger.poll(context)
            ]
            if not firings:
                continue

            workflow_oid = str(workflow.db_id)
            subscriptions = self._subscription_provider.get_subscriptions_for_workflow(
                workflow_oid
            )
            for subscription in subscriptions:
                try:
                    self._process(workflow, subscription, firings, now)
                except Exception:
                    development_logger.error(
                        "Project workflow engine failed to process workflow %r for project %r",
                        workflow_oid,
                        subscription.project_oid,
                        exc_info=True,
                    )

        self._mark_consumed(pending_events)
        self._set_last_tick(now)

    def _process(
        self,
        workflow: Workflow,
        subscription: WorkflowSubscription,
        firings: list[TriggerFiring],
        now: datetime,
    ) -> None:
        # Nothing to run for an orphaned subscription whose project was
        # deleted; not an error, just skip it silently.
        project = self._db_manager.get_item(Project, oid=subscription.project_oid)
        if project is None:
            return

        if self._is_due(workflow, subscription, project, firings, now):
            development_logger.debug(
                f"Running workflow {workflow.name} for subscription {subscription.db_id} and project {project.abbreviation}"
            )
            self._execute(workflow, subscription, project, now)

    def _is_due(
        self,
        workflow: Workflow,
        subscription: WorkflowSubscription,
        project: Project,
        firings: list[TriggerFiring],
        now: datetime,
    ) -> bool:
        """
        Decides whether `workflow` should run for `subscription`'s project.

        Gates are ordered cheapest first; `check_conditions` runs last since
        it is the only one that touches the database again.
        """
        if not subscription.enabled:
            return False

        # A subscription's own start/end wins; falling back to the project's
        # start/end matches the spec's "defaults to project start/end".
        window_start = ensure_utc(subscription.start) or ensure_utc(project.start)
        if window_start is not None and now < window_start:
            return False

        window_end = ensure_utc(subscription.end) or ensure_utc(project.end)
        if window_end is not None and now > window_end:
            return False

        # A firing with project_oid=None (e.g. every time trigger) applies to
        # every subscriber; one with a project_oid set (an event trigger)
        # only applies to that specific project's subscription.
        if not any(
            firing.project_oid in (None, subscription.project_oid) for firing in firings
        ):
            return False

        if workflow.repetitions is not None:
            executed_count = (
                self._execution_provider.get_number_of_executions_for_subscription(
                    subscription.project_oid, subscription.workflow_oid
                )
            )
            if executed_count >= workflow.repetitions:
                return False

        if workflow.cooldown > 0:
            last_execution = self._execution_provider.get_last_execution(
                subscription.project_oid, subscription.workflow_oid
            )
            if last_execution is not None:
                cooldown_ends = ensure_utc(last_execution.executed) + timedelta(
                    seconds=workflow.cooldown
                )
                if now < cooldown_ends:
                    return False

        return workflow.check_conditions(project, db_manager=self._db_manager)

    def _execute(
        self,
        workflow: Workflow,
        subscription: WorkflowSubscription,
        project: Project,
        now: datetime,
    ) -> None:
        """
        Runs `workflow`'s actions for `project` and logs the outcome.

        The execution row is written with status "running" *before* any
        action executes, so a crash mid-run still consumes a repetition and
        starts the cooldown instead of being retried every tick.
        """
        execution = self._execution_provider.create_execution(
            WorkflowExecution(
                project_oid=subscription.project_oid,
                workflow_oid=subscription.workflow_oid,
                executed=now,
                status="running",
            )
        )

        for index, action in enumerate(workflow.actions or []):
            development_logger.debug(
                f"Running action {action.TYPE} for {workflow.name} for {subscription.db_id} and project {project.abbreviation}"
            )
            try:
                action.run(project, workflow)
            except Exception as exception:
                execution.status = "failed"
                execution.error = f"{type(action).__name__}: {exception}"
                execution.failed_action_index = index
                break  # stop at the first failing action, do not run the rest
        else:
            # for/else: this only runs if the loop finished without break,
            # i.e. every action (or there were none) succeeded.
            execution.status = "success"

        self._execution_provider.update_execution(execution)

    # ---- WorkflowEvent draining ----

    def _drain_events(
        self, now: datetime
    ) -> tuple[list[WorkflowEvent], dict[str, list[TriggerFiring]]]:
        events = (
            self._db_manager.get_items(WorkflowEvent, search_filter={"consumed": False})
            or []
        )
        pending = [event for event in events if ensure_utc(event.occurred) <= now]

        events_by_name: dict[str, list[TriggerFiring]] = {}
        for event in pending:
            events_by_name.setdefault(event.event, []).append(
                TriggerFiring(
                    occurred=ensure_utc(event.occurred),
                    payload=event.payload,
                    project_oid=event.project_oid,
                )
            )
        return pending, events_by_name

    def _mark_consumed(self, events: list[WorkflowEvent]) -> None:
        # Marked, not deleted: the row stays as an audit trail of what the
        # engine has already handed to its triggers.
        for event in events:
            event.consumed = True
            self._db_manager.add_item(event)

    # ---- last-tick persistence ----

    def _last_tick(self) -> datetime | None:
        storage = self._db_manager.get_item(
            PersistentServiceStorage,
            search_filter={"service_id": _PERSISTENT_STORAGE_SERVICE_ID},
        )
        if storage is None or "last_tick" not in storage.content:
            return None
        return ensure_utc(datetime.fromisoformat(storage.content["last_tick"]))

    def _set_last_tick(self, now: datetime) -> None:
        storage = self._db_manager.get_item(
            PersistentServiceStorage,
            search_filter={"service_id": _PERSISTENT_STORAGE_SERVICE_ID},
        )
        if storage is None:
            storage = PersistentServiceStorage(
                service_id=_PERSISTENT_STORAGE_SERVICE_ID, content={}
            )
        storage.content = {"last_tick": now.isoformat()}
        self._db_manager.add_item(storage)
