import logging
import os
from datetime import date, timedelta
from logging.handlers import TimedRotatingFileHandler

production_logger = logging.getLogger(
    "perseus-production"
)  # should be used for production relevant information
development_logger = logging.getLogger(
    "perseus-development"
)  # should be used for debug messages and information for development

current_directory = os.path.dirname(os.path.realpath(__file__))

if len(production_logger.handlers) == 0:
    production_logger.setLevel(logging.INFO)  # don't show debug messages in production
    handler = TimedRotatingFileHandler(
        filename=current_directory + "/../../logs/today.log", when="midnight"
    )  # saving today's production log
    handler.rotation_filename = (
        lambda self: current_directory
        + "/../../logs/"
        + (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
        + ".log"
    )  # rename file after midnight
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    production_logger.addHandler(handler)

if len(development_logger.handlers) == 0:
    development_logger.setLevel(logging.DEBUG)  # show all messages
    handler = TimedRotatingFileHandler(
        filename=current_directory + "/../../logs/today-dev.log", when="midnight"
    )  # saving today's production log
    handler.rotation_filename = (
        lambda self: current_directory
        + "/../../logs/"
        + (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
        + "-dev.log"
    )  # rename file after midnight
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    development_logger.addHandler(handler)
