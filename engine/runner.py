"""
runner.py — Executes a raw SQL string against an active psycopg2 cursor
and returns a structured QueryOutcome value object.

Design:
  SqlRunner is instantiated with a cursor (dependency injection).
  A single public method, run(sql), returns a QueryOutcome.
  All psycopg2 exceptions are caught and re-raised as Odoo UserError.
"""
from odoo.exceptions import UserError


class QueryOutcome:
    """
    Value object carrying the result of one SQL execution.

    Attributes
    ----------
    columns : list[str]
        Ordered column names. Empty when the statement yields no result set.
    rows    : list[tuple]
        All data rows from fetchall(). Empty for non-SELECT statements.
    affected : int
        Row count reported by the cursor after execution.
    """

    __slots__ = ("columns", "rows", "affected")

    def __init__(self, columns, rows, affected):
        self.columns  = columns
        self.rows     = rows
        self.affected = affected

    @property
    def has_tabular_data(self):
        """True when column names and at least one data row are both present."""
        return bool(self.columns and self.rows)


class SqlRunner:
    """
    Cursor wrapper that executes SQL and returns a QueryOutcome.

    Parameters
    ----------
    cursor : psycopg2 cursor
        Active database cursor, typically ``env.cr`` from an Odoo model.
    """

    def __init__(self, cursor):
        self._cur = cursor

    def run(self, sql_text):
        """
        Execute *sql_text* and return a QueryOutcome.

        Raises odoo.exceptions.UserError on any database failure.
        """
        if not (sql_text and sql_text.strip()):
            return QueryOutcome(columns=[], rows=[], affected=0)

        self._dispatch(sql_text)
        col_names, data_rows = self._gather_results()
        tally = self._cur.rowcount

        return QueryOutcome(columns=col_names, rows=data_rows, affected=tally)

    def _dispatch(self, sql_text):
        try:
            self._cur.execute(sql_text)
        except Exception as exc:
            raise UserError(exc) from exc

    def _gather_results(self):
        try:
            if not self._cur.description:
                return [], []
            col_names = [col[0] for col in self._cur.description]
            data_rows = self._cur.fetchall()
            return col_names, data_rows
        except Exception as exc:
            raise UserError(exc) from exc
