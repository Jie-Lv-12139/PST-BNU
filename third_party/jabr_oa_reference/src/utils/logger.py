"""Structured iteration logger for the OA algorithm."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass  # OAResult imported lazily to avoid circular imports


def get_oa_logger(verbose: bool = False) -> logging.Logger:
    """Create or retrieve the OA logger with appropriate level."""
    logger = logging.getLogger("OA")
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = logging.Formatter("[OA] %(message)s")
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    return logger


class OAIterationLogger:
    """Structured logger for OA algorithm iterations."""

    def __init__(self, verbose: bool = False) -> None:
        self._log = get_oa_logger(verbose)
        self._verbose = verbose

    def log_step(self, step: str, **kwargs: object) -> None:
        """Log a single algorithm step.

        Parameters
        ----------
        step : str
            Step identifier, e.g. 'Step 1', 'Step 3'.
        **kwargs
            Arbitrary key=value pairs to include in the log line.
        """
        parts = [f"{k}={v}" for k, v in kwargs.items()]
        msg = f"{step}: {', '.join(parts)}" if parts else step
        self._log.info(msg)

    def log_result(self, result: object) -> None:
        """Log the final OA result."""
        # Avoid importing OAResult at module level
        r = result  # type: ignore[assignment]
        self._log.info(
            "Result: %s, I=%d, Obj=%.4f, OAG=%.4f%%",
            getattr(r, "status", "unknown"),
            getattr(r, "iterations", 0),
            getattr(r, "best_obj", float("inf")),
            getattr(r, "oag", 0.0),
        )
