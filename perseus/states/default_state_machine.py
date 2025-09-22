from perseus.state_machine import StateMachine, Path
from perseus.datamanager import DatabaseManager, StoredStateMachine


def default_state_machine() -> StateMachine:
    """
    Creates a new state machine that will be added to every new project created by CreateProject service.

    :return: The state machine
    :rtype: StateMachine
    """
    db_manager = DatabaseManager()
    default = db_manager.get_item(
        StoredStateMachine, search_filter={"state_machine_id": "default"}
    )
    if default is None:
        return StateMachine(Path(("InitialState", None), ("Archive", None)))
    return default.state_machine
