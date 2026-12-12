"""Clause-level redlines for vendor agreements."""

from .diffing import DiffResult, diff
from .model import Clause, Finding, Record

__all__ = ["Clause", "DiffResult", "Finding", "Record", "diff"]
__version__ = "0.1.0"
