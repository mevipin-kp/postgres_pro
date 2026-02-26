"""
engine — low-level SQL execution and HTML table rendering.

  SqlRunner    : executes SQL, returns a QueryOutcome value object.
  QueryOutcome : structured result carrier (columns, rows, affected count).
  TablePainter : converts a QueryOutcome into an HTML table string.
"""
from .runner import SqlRunner, QueryOutcome
from .painter import TablePainter

__all__ = ["SqlRunner", "QueryOutcome", "TablePainter"]
