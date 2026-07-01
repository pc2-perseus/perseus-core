from collections.abc import Callable
from typing import Any

from blinker import signal


def receiver(signal_name: str):
    """
    Decorates a function as a receiver for the given signal.

    The decorated function is connected to the named Blinker signal immediately.
    """

    def decorator(func: Callable[..., Any]):
        signal(signal_name).connect(func, weak=False)
        return func

    return decorator

