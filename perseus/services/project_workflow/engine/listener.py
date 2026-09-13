import threading
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from blinker import signal
from bson import ObjectId

from perseus.datamanager import DatabaseItem, DatabaseManager, Project
from perseus.datamanager.ProjectWorkflow import Workflow, WorkflowEvent
from perseus.datamanager.ProjectWorkflow.Trigger import WorkflowTriggerEvent
from perseus.logger import development_logger

_DROP = object()


def _sanitize_value(value: Any) -> Any:
    """Reduces a single payload value to something JSON-safe, or `_DROP`."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, DatabaseItem):
        # Live domain objects (e.g. a Project) must never be persisted as
        # part of an event's payload.
        return _DROP
    if isinstance(value, dict):
        return _sanitize_payload(value)
    if isinstance(value, (list, tuple)):
        sanitized_items = [_sanitize_value(item) for item in value]
        return [item for item in sanitized_items if item is not _DROP]
    return _DROP


def _sanitize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Keeps only JSON-safe values from a Blinker signal's payload."""
    sanitized = {key: _sanitize_value(value) for key, value in payload.items()}
    return {key: value for key, value in sanitized.items() if value is not _DROP}


def _extract_project_oid(sender: Any, payload: dict[str, Any]) -> str | None:
    """
    Identifies the project an event's payload is about, if any.

    `send_database_item_signal` puts the changed object under the "object"
    key (which is a `Project` for `Project.*` signals); `WorkflowActionEventTrigger`
    instead sets "project_id"/"project_oid" directly and uses the action
    itself as the sender. Both are checked so either origin scopes correctly.
    """
    candidate = payload.get("object", sender)
    if isinstance(candidate, Project):
        return str(candidate.db_id)

    for key in ("project_oid", "project_id"):
        if payload.get(key) is not None:
            return str(payload[key])

    return None


class WorkflowEventListener:
    """
    Bridges instantaneous Blinker signals into the durable `WorkflowEvent`
    queue the engine drains once per tick.

    A `WorkflowTrigger` only decides whether an event matters
    (`WorkflowTriggerEvent.poll`); this class decides when PERSEUS hears
    about it in the first place, and makes sure that knowledge survives a
    restart instead of living only on the stack of whichever signal fired.
    """

    # when a workflow was added, updated or deleted the signal handling must be synced
    _RESYNC_SIGNALS = ("Workflow.add", "Workflow.update", "Workflow.delete")

    def __init__(self, db_manager: DatabaseManager):
        self._db_manager = db_manager
        self._connected: dict[str, Callable[..., None]] = {}
        # Guards `_connected` and the signal connect/disconnect calls that
        # keep it in sync: sync() can be called concurrently from the
        # engine's own tick and from a Workflow.add/update/delete signal
        # fired on a request-handling thread, and an unguarded interleaving
        # could connect two handlers for the same event name - one of them
        # would then never be found again to disconnect.
        self._lock = threading.Lock()
        for resync_signal_name in self._RESYNC_SIGNALS:
            signal(resync_signal_name).connect(self._on_workflow_changed, weak=False)

    def close(self) -> None:
        """Disconnects every signal this listener is connected to."""
        for resync_signal_name in self._RESYNC_SIGNALS:
            signal(resync_signal_name).disconnect(self._on_workflow_changed)
        with self._lock:
            for event_name, handler in self._connected.items():
                signal(event_name).disconnect(handler)
            self._connected.clear()

    def _on_workflow_changed(self, sender: Any, **kwargs: Any) -> None:
        self.sync()

    def sync(self) -> None:
        """
        Connects a handler for every event name currently referenced by a
        `WorkflowTriggerEvent`, and disconnects handlers for names no
        workflow references anymore.
        """

        workflows = self._db_manager.get_items(Workflow) or []

        # getting every signal a WorkflowTriggerEvent defined
        wanted_event_names = {
            trigger.event
            for workflow in workflows
            for trigger in workflow.triggers
            if isinstance(trigger, WorkflowTriggerEvent)
        }

        with self._lock:
            # connect to every signal one of the Trigger wants
            for event_name in wanted_event_names - self._connected.keys():
                handler = self._make_handler(event_name)
                signal(event_name).connect(handler, weak=False)
                self._connected[event_name] = handler

            # disconnect to signals no Trigger wants anymore
            for event_name in self._connected.keys() - wanted_event_names:
                signal(event_name).disconnect(self._connected.pop(event_name))

    # creating a handler for a signal - this will be called when a signal is fired
    def _make_handler(self, event_name: str) -> Callable[..., None]:
        def handler(sender: Any, payload: dict[str, Any] | None = None) -> None:
            self._record(event_name, sender, payload or {})

        return handler

    # called by an handler and saves the event to DB
    def _record(self, event_name: str, sender: Any, payload: dict[str, Any]) -> None:
        event = WorkflowEvent(
            event=event_name,
            occurred=datetime.now(timezone.utc),
            payload=_sanitize_payload(payload),
            project_oid=_extract_project_oid(sender, payload),
        )
        if self._db_manager.add_item(event) is None:
            development_logger.error("Could not persist workflow event %r", event_name)
