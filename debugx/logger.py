"""Logging configuration for debugx.

debugx logs to a dedicated ``debugx`` logger namespace only. It never
configures the root logger and never emits anything unless the host
application (or the CLI, in verbose mode) opts in, so importing debugx is
silent by default -- as expected of a well-behaved library.
"""

from __future__ import annotations

import logging

_LOGGER_NAME = "debugx"
_configured = False


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a namespaced logger under the ``debugx`` hierarchy.

    Args:
        name: Optional dotted suffix, e.g. ``"collectors.git"`` produces a
            logger named ``debugx.collectors.git``.

    Returns:
        A standard library :class:`logging.Logger`.
    """
    full_name = _LOGGER_NAME if not name else f"{_LOGGER_NAME}.{name}"
    logger = logging.getLogger(full_name)
    if not _configured:
        logger.addHandler(logging.NullHandler())
    return logger


def enable_verbose_logging(level: int = logging.DEBUG) -> None:
    """Attach a stream handler to the debugx logger namespace.

    This is called by the CLI when ``--verbose`` is passed. Library users
    embedding debugx in an application should instead configure the
    ``debugx`` logger themselves using standard ``logging`` APIs.
    """
    global _configured
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(handler)
    _configured = True
