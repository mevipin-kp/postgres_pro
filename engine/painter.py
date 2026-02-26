"""
painter.py — Converts a QueryOutcome into a styled HTML table string.

Visual design:
  - Header row    : solid #996acc background, white bold uppercase text.
  - Even rows     : soft ice-blue (#eef4fb).
  - Odd rows      : clean white (#ffffff).
  - Row-number    : plain bold grey number, fixed narrow gutter.
  - Cell borders  : light grey (#dee2e6).
  - Table wrapper : drop shadow, rounded corners, single scroll container.
  - Font          : system sans-serif stack.
  - Column sizing : fully dynamic — browser sizes each column to its
                    content; table always fills 100% of the container.
                    No truncation, no ellipsis, no fixed pixel widths.
  - Scrolling     : horizontal when content exceeds container width;
                    vertical after _MAX_VISIBLE_ROWS rows.
"""

# ---------------------------------------------------------------------------
# Colour tokens
# ---------------------------------------------------------------------------
_HEADER_BG   = "#71639e"
_HEADER_FG   = "#ffffff"
_ROW_EVEN_BG = "#eef4fb"
_ROW_ODD_BG  = "#ffffff"
_CELL_BORDER = "#dee2e6"
_SEQ_FG      = "#555555"
_TABLE_SHADOW = "0 4px 16px rgba(0,0,0,.10)"

# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------
_MAX_VISIBLE_ROWS = 20      # rows before vertical scroll kicks in
_MAX_VISIBLE_COLS = 8       # used only for the hint bar label
_SEQ_COL_WIDTH    = 42      # px — fixed gutter for row numbers only
_ROW_HEIGHT_PX    = 40      # px — approximate row height for max-height calc
_HEADER_HEIGHT_PX = 44      # px

# Stripe lookup (position starts at 1)
_ROW_PALETTE = {0: _ROW_ODD_BG, 1: _ROW_EVEN_BG}

# HTML escape pairs — list for deterministic order
_HTML_CHARS = [("&", "&amp;"), ("<", "&lt;"), (">", "&gt;")]

# ---------------------------------------------------------------------------
# Shared CSS fragments
# ---------------------------------------------------------------------------
_FONT_STACK = (
    "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;"
)

# Data cell — nowrap keeps values on one line; min-width prevents collapse;
# no max-width so the browser can grow columns to fit wider content.
_DATA_CELL_STYLE = (
    "padding:9px 14px;"
    "border:1px solid " + _CELL_BORDER + ";"
    "font-size:13px;"
    "white-space:nowrap;"
    "min-width:80px;"
    "vertical-align:middle;"
    "text-align:left;"
    + _FONT_STACK
)

# Header cell — same rules: nowrap + min-width, no max-width.
_HEADER_CELL_STYLE = (
    "padding:11px 14px;"
    "text-align:left;"
    "font-size:11px;"
    "font-weight:700;"
    "letter-spacing:.06em;"
    "text-transform:uppercase;"
    "color:" + _HEADER_FG + ";"
    "border:1px solid rgba(255,255,255,.15);"
    "white-space:nowrap;"
    "min-width:80px;"
    "background-color:" + _HEADER_BG + ";"
    + _FONT_STACK
)


class TablePainter:
    """Stateless utility. Call TablePainter.build(outcome) to get HTML."""

    @classmethod
    def build(cls, outcome):
        """Return styled HTML table, or '' when outcome has no tabular data."""
        if not outcome.has_tabular_data:
            return ""
        col_count = len(outcome.columns)
        row_count = len(outcome.rows)
        header    = cls._header_row(outcome.columns)
        body      = cls._body_rows(outcome.rows)
        return cls._wrap(header, body, col_count, row_count)

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------
    @classmethod
    def _header_row(cls, columns):
        gutter = (
            "<th style='"
            "width:{w}px;min-width:{w}px;max-width:{w}px;"
            "background-color:{bg};border:none;'></th>"
        ).format(w=_SEQ_COL_WIDTH, bg=_HEADER_BG)

        cells = "".join(
            "<th style='{s}' title='{n}'>{n}</th>".format(
                s=_HEADER_CELL_STYLE, n=col
            )
            for col in columns
        )
        return (
            "<tr style='background-color:{bg};'>{gutter}{cells}</tr>"
        ).format(bg=_HEADER_BG, gutter=gutter, cells=cells)

    # ------------------------------------------------------------------
    # Body
    # ------------------------------------------------------------------
    @classmethod
    def _body_rows(cls, rows):
        return "".join(
            cls._data_row(pos, row)
            for pos, row in enumerate(rows, start=1)
        )

    @classmethod
    def _data_row(cls, position, row):
        bg = _ROW_PALETTE[position % 2]

        seq = (
            "<td style='"
            "text-align:center;vertical-align:middle;"
            "padding:6px 8px;border:1px solid {border};"
            "width:{w}px;min-width:{w}px;max-width:{w}px;"
            "font-weight:700;font-size:12px;color:{fg};{font}'>"
            "{pos}</td>"
        ).format(
            border=_CELL_BORDER, w=_SEQ_COL_WIDTH,
            fg=_SEQ_FG, font=_FONT_STACK, pos=position,
        )

        cells = "".join(
            "<td style='{s}' title='{v}'>{v}</td>".format(
                s=_DATA_CELL_STYLE, v=cls._escape(val)
            )
            for val in row
        )
        return (
            "<tr style='background-color:{bg};transition:background .15s;'>"
            "{seq}{cells}</tr>"
        ).format(bg=bg, seq=seq, cells=cells)

    # ------------------------------------------------------------------
    # Escape
    # ------------------------------------------------------------------
    @staticmethod
    def _escape(value):
        if value is None:
            return ""
        text = str(value)
        for char, safe in _HTML_CHARS:
            text = text.replace(char, safe)
        return text

    # ------------------------------------------------------------------
    # Wrapper
    # ------------------------------------------------------------------
    @staticmethod
    def _wrap(header, body, col_count, row_count):
        """
        Single div wrapper:
          - width:100%        → always fills the Odoo form sheet, no gap.
          - overflow-x:auto   → horizontal scroll only when content overflows.
          - overflow-y:auto   → vertical scroll after _MAX_VISIBLE_ROWS rows.
          - table-layout:auto → browser sizes each column to its content.
          - width:100% on table → table fills the wrapper when cols are few.
        """
        need_v = row_count > _MAX_VISIBLE_ROWS
        vis_h  = _HEADER_HEIGHT_PX + min(row_count, _MAX_VISIBLE_ROWS) * _ROW_HEIGHT_PX

        # Hint bar
        hints = []
        if col_count > _MAX_VISIBLE_COLS:
            hints.append(
                "&#8596;&nbsp;{} columns — scroll right to see all".format(col_count)
            )
        if need_v:
            hints.append(
                "&#8595;&nbsp;{} rows — scroll down to see all".format(row_count)
            )
        hint_html = ""
        if hints:
            hint_html = (
                "<div style='font-size:11px;color:#6c757d;"
                "padding:3px 0 5px;text-align:right;{font}'>"
                "{msg}</div>"
            ).format(font=_FONT_STACK, msg=" &nbsp;|&nbsp; ".join(hints))

        wrapper_style = (
            "display:block;"
            "width:100%;"
            "max-width:100%;"
            "overflow-x:auto;"
            "overflow-y:{oy};"
            "max-height:{mh}px;"
            "border-radius:10px;"
            "box-shadow:{shadow};"
            "border:1px solid {border};"
        ).format(
            oy="auto" if need_v else "hidden",
            mh=vis_h,
            shadow=_TABLE_SHADOW,
            border=_CELL_BORDER,
        )

        # table-layout:auto + width:100% = fill container AND size to content
        table_style = (
            "border-collapse:collapse;"
            "table-layout:auto;"
            "width:100%;"
        )

        return (
            "{hint}"
            "<div style='{wrapper}'>"
            "<table style='{table}'>"
            "<thead style='position:sticky;top:0;z-index:2;'>{head}</thead>"
            "<tbody>{body}</tbody>"
            "</table>"
            "</div>"
        ).format(
            hint=hint_html,
            wrapper=wrapper_style,
            table=table_style,
            head=header,
            body=body,
        )
