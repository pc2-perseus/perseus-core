from typing import TYPE_CHECKING

from perseus.config import WORKFLOW_ENGINE_ENABLED
from perseus.logger import production_logger
from perseus.utils import add_cronjob

if TYPE_CHECKING:
    from perseus.container import Container
    from perseus.services.project_workflow.engine.listener import WorkflowEventListener


def initialize_workflow_event_listener(
    container: "Container",
) -> "WorkflowEventListener | None":
    """
    Start the process-local listener that persists workflow events.

    A worker only relearns which events matter when a Workflow.add/update/delete
    signal fires in its own process - which happens only in whichever worker
    served that particular request. With more than one worker, every other
    worker would otherwise keep listening for a stale set of events
    indefinitely, so each worker also resyncs on its own schedule, independent
    of the primary-only engine cronjob.
    """
    if not WORKFLOW_ENGINE_ENABLED:
        return None

    listener = container.workflow_event_listener()
    listener.sync()
    add_cronjob(listener.sync, "* * * * *", name="Project workflow listener resync")
    production_logger.info("Project workflow event listener started")
    return listener


def initialize_workflow_engine(container: "Container") -> None:
    """
    Wires up and starts the project workflow execution engine.

    Registers a once-a-minute cronjob that drives `WorkflowEngine.tick()`.
    Like every other cronjob in PERSEUS, a tick only ever runs in whichever
    worker registered it, so this must be called exactly once, from the
    primary worker's startup.

    :param container: The application's DI container, used to build the engine
    :type container: Container
    """
    if not WORKFLOW_ENGINE_ENABLED:
        production_logger.info("Project workflow engine is disabled, skipping startup")
        return

    engine = container.workflow_engine()
    add_cronjob(engine.tick, "* * * * *", name="Project workflow engine")
    production_logger.info("Project workflow engine started")
