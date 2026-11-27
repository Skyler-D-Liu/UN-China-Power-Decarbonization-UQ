"""LEAP backends: real COM connection, synthetic mock, and model evaluator."""

import logging
from typing import Union

from .connection import HAS_WIN32COM, LEAPConnection
from .mock import MockLEAPConnection

logger = logging.getLogger(__name__)


def get_leap_connection(use_mock: bool = False, **kwargs) -> Union[LEAPConnection, MockLEAPConnection]:
    """Return a mock connection when requested or when pywin32 is unavailable."""
    if use_mock or not HAS_WIN32COM:
        if not use_mock:
            logger.warning("pywin32 not available, using mock connection")
        return MockLEAPConnection(**kwargs)
    return LEAPConnection(**kwargs)


from .modifier import LEAPModelModifier  # noqa: E402
from .evaluator import LEAPEvaluator  # noqa: E402

__all__ = [
    "HAS_WIN32COM",
    "LEAPConnection",
    "LEAPEvaluator",
    "LEAPModelModifier",
    "MockLEAPConnection",
    "get_leap_connection",
]
