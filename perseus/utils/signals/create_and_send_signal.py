import logging
from enum import Enum
from typing import TYPE_CHECKING, Any

from blinker import signal

from perseus.logger import development_logger

if TYPE_CHECKING:
    from perseus.datamanager import DatabaseItem

logger = logging.getLogger(__name__)


class DatabaseItemEventType(str, Enum):
    """
    Enumeration for database item event types.

    This class provides constants representing the types of events
    that can be performed on a database item, such as creation,
    updating, or deletion.
    """

    CREATE = "add"
    UPDATE = "update"
    DELETE = "delete"


def create_and_send_signal(sender: Any, signal_name: str, payload: dict | None = None):
    """
    Sends a signal to registered receivers if there are any.

    This function creates a signal identified by a name and sends it along with
    an optional payload to all receivers that have registered interest in the
    signal. If no receivers are registered for the signal, it will not be sent.

    Parameters:
    sender : Any
        The originator of the signal. This is typically the object or class
        instance sending the signal.
    signal_name : str
        The unique name identifying the signal to be sent.
    payload : dict | None
        An optional dictionary holding additional data to be transmitted with the
        signal. Defaults to None.

    Raises:
        None
    """
    signal_to_send = signal(signal_name)

    for receiver in signal_to_send.receivers_for(sender):
        try:
            receiver(sender, payload=payload)
        except Exception:
            development_logger.error(
                "Signal handler %r raised an exception for signal %r",
                receiver,
                signal_name,
            )


def send_database_item_signal(
    sender: "DatabaseItem",
    event: DatabaseItemEventType,
    additional_payload: dict | None = None,
):
    """
    Sends a database item signal based on the event type and sender object.

    This function constructs a signal name based on the sender's class name and
    the corresponding event type. It then creates a payload containing the sender
    object along with any additional payload provided, and sends the constructed
    signal.

    Parameters:
    sender (DatabaseItem): The database object that emits the signal.
    event (DatabaseItemEventType): The type of the signal event to be triggered.
    additional_payload (dict | None): A dictionary containing additional data
        to be included in the signal payload. Defaults to None.

    Returns:
    None

    Raises:
    None
    """
    signal_name = f"{sender.__class__.__name__}.{event.value}"

    payload = {"object": sender, **(additional_payload or {})}

    create_and_send_signal(sender, signal_name, payload=payload)
