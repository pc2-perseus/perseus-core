import inspect

import perseus.services
from perseus.logger import production_logger


def initialize_services():  # pragma: no cover
    """
    Initializes all services when starting PERSEUS.
    """
    production_logger.info("Starting to initialize all services")
    for item in inspect.getmembers(perseus.services, inspect.isclass):
        if (
            issubclass(item[1], perseus.services.BaseService)
            and not item[0] == perseus.services.BaseService.__name__
            and not item[0] == perseus.services.VerticalCardListService.__name__
        ):
            production_logger.info("Initializing service '%s'", item[0])
            item[1].initialize()
    production_logger.info("All services are initialized")
