import inspect

import perseus.states
from perseus.logger import production_logger


def initialize_states():  # pragma: no cover
    """
    Initializes all states when starting PERSEUS.
    """
    production_logger.info("Starting to initialize all states")
    for item in inspect.getmembers(perseus.states, inspect.isclass):
        if (
            issubclass(item[1], perseus.states.BaseState)
            and not item[0] == perseus.states.BaseState.__name__
            and not item[0] == perseus.states.PushState.__name__
        ):
            production_logger.info("Initializing state '%s'", item[0])
            item[1].initialize()
            item[1].enable_pretreatment()
    production_logger.info("All states are initialized")
