"""
workbench.py — Persistent Odoo model representing a saved, executable SQL statement.
"""
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import csv
import io
import base64
from ..engine import SqlRunner, TablePainter

# Modules that ship with every Odoo instance (base install)
_BASE_MODULES = frozenset(["base", "mail", "web", "bus"])


class PostgresPro(models.Model):
    """Persistent record for a named, runnable SQL statement."""

    _name = "postgres.pro"
    _description = "Postgres Pro — run PostgreSQL statements from Odoo"
    _order = "module_installed desc, id desc"
    _rec_name = "annotation"

    # ------------------------------------------------------------------ #
    #  Fields                                                              #
    # ------------------------------------------------------------------ #

    active = fields.Boolean(default=True)

    statement = fields.Text(
        string="SQL Statement",
        help="Type the query you want to execute.",
    )
    annotation = fields.Char(
        string="Description",
        help="Optional helpful note about the current query.",
    )

    # Required Odoo module for this query (e.g. 'stock', 'sale', 'account').
    # Leave blank for queries that only use base tables.
    required_module = fields.Char(
        string="Required Module",
        help="The Odoo technical module name this query needs (e.g. stock, sale, account). "
             "Leave blank for base-only queries.",
    )

    # Computed at read-time: True when required_module is blank OR installed.
    module_installed = fields.Boolean(
        string="Module Available",
        compute="_compute_module_installed",
        store=True,         # stored so we can filter/sort in SQL
        compute_sudo=True,
    )

    # Output fields — cleared before each new run
    row_tally      = fields.Text(string="Rowcount")
    result_display = fields.Html(string="HTML")

    # Tab bar HTML
    tab_bar_html = fields.Html(
        string="Tabs",
        compute="_compute_tab_bar_html",
        store=False,
        sanitize=False,
    )

    # ------------------------------------------------------------------ #
    #  Name / display                                                      #
    # ------------------------------------------------------------------ #

    def name_get(self):
        result = []
        for rec in self:
            if rec.annotation:
                label = rec.annotation
            elif rec.statement:
                snippet = rec.statement.strip().replace("\n", " ")
                label = snippet[:40] + ("…" if len(snippet) > 40 else "")
            else:
                label = "Query #{}".format(rec.id)
            # Append a lock badge when the required module is missing
            if rec.required_module and not rec.module_installed:
                label = "🔒 " + label
            result.append((rec.id, label))
        return result

    # ------------------------------------------------------------------ #
    #  Computed                                                            #
    # ------------------------------------------------------------------ #

    @api.depends("required_module")
    def _compute_module_installed(self):
        """
        A query is 'available' when:
          • required_module is blank  (base-only query), OR
          • required_module is in _BASE_MODULES, OR
          • the named module has state='installed' in ir.module.module
        """
        # Build a set of all currently installed module names in one query
        installed = set(
            self.env["ir.module.module"].sudo().search([
                ("state", "=", "installed")
            ]).mapped("name")
        ) | _BASE_MODULES

        for rec in self:
            mod = (rec.required_module or "").strip()
            rec.module_installed = (not mod) or (mod in installed)

    def _compute_tab_bar_html(self):
        """Render one active tab for the current record."""
        wrapper_tpl = (
            "<div style='"
            "display:flex;flex-wrap:nowrap;gap:3px;align-items:flex-end;"
            "padding:8px 0 0;border-bottom:2px solid #71639e;"
            "'>{tabs}</div>"
        )
        for rec in self:
            label   = rec.annotation or "Query #{}".format(rec.id or "New")
            display = label if len(label) <= 26 else label[:24] + "\u2026"
            active_tab = (
                "<span style='"
                "display:inline-flex;align-items:center;gap:6px;"
                "padding:7px 16px;background:#71639e;color:#fff;"
                "border-radius:6px 6px 0 0;font-size:12px;font-weight:700;"
                "font-family:-apple-system,\"Segoe UI\",Roboto,sans-serif;"
                "border:1px solid #71639e;border-bottom:2px solid #71639e;"
                "white-space:nowrap;cursor:default;' title='{full}'"
                ">&#x25CF;&nbsp;{label}</span>"
            ).format(label=display, full=label)
            rec.tab_bar_html = wrapper_tpl.format(tabs=active_tab)


    # ------------------------------------------------------------------ #
    #  Open workbench on latest record (called by server action menu)    #
    # ------------------------------------------------------------------ #

    @api.model
    def action_open_workbench(self):
        """Always open the form on the most recent saved record so buttons are visible."""
        record = self.search([('active', '=', True)], order='id desc', limit=1)
        if not record:
            raise UserError(_("No saved queries found. Please add data first."))
        return {
            'type':      'ir.actions.act_window',
            'name':      'Home',
            'res_model': 'postgres.pro',
            'res_id':    record.id,
            'view_mode': 'form',
            'views':     [(False, 'form')],
            'target':    'current',
            'context':   {'create': False, 'delete': False, 'form_view_initial_mode': 'edit'},
        }

    # ------------------------------------------------------------------ #
    #  Button actions                                                      #
    # ------------------------------------------------------------------ #

    def open_save_query_wizard(self):
        """Open the Save Query popup pre-filled with the current statement."""
        self.ensure_one()
        return {
            "type":      "ir.actions.act_window",
            "name":      _("Save Query"),
            "res_model": "save.query.wizard",
            "view_mode": "form",
            "target":    "new",
            "context": {
                "default_statement":       self.statement or "",
                "default_annotation":      self.annotation or "",
                "default_required_module": self.required_module or "",
            },
        }

    def open_saved_queries_list(self):
        """Open the list view of all saved queries."""
        return {
            "type":      "ir.actions.act_window",
            "name":      _("Saved Queries"),
            "res_model": "postgres.pro",
            "view_mode": "list,form",
            "target":    "current",
            "context":   {"search_default_available_only": 1},
        }

    def open_edit_query_dialog(self):
        """Open the edit popup for this saved query."""
        self.ensure_one()
        return {
            "type":      "ir.actions.act_window",
            "name":      _("Edit Query"),
            "res_model": "postgres.pro",
            "res_id":    self.id,
            "view_mode": "form",
            "views":     [(self.env.ref("postgres_pro.workbench_edit_form_view").id, "form")],
            "target":    "new",
        }

    def action_save_edit(self):
        """Close the edit popup — changes are auto-saved by Odoo on button click."""
        self.ensure_one()
        return {"type": "ir.actions.act_window_close"}

    def action_delete_query(self):
        """Permanently delete this query and return to the list."""
        self.ensure_one()
        self.unlink()
        return {
            "type":      "ir.actions.act_window",
            "name":      _("Saved Queries"),
            "res_model": "postgres.pro",
            "view_mode": "list,form",
            "target":    "current",
            "context":   {"search_default_available_only": 1},
        }

    def run_statement(self):
        """Execute the stored SQL and render results."""
        for entry in self.sudo():
            output = {"row_tally": False, "result_display": False}
            if not entry.statement:
                entry.update(output)
                continue
            # Block execution when the required module is not installed
            if entry.required_module and not entry.module_installed:
                raise UserError(_(
                    "This query requires the '%(mod)s' module which is not installed.\n"
                    "Install it from Apps and try again.",
                    mod=entry.required_module,
                ))
            outcome = SqlRunner(entry.env.cr).run(entry.statement)
            output["row_tally"] = _("{count} row{plural} processed").format(
                count=outcome.affected,
                plural="s" if outcome.affected > 1 else "",
            )
            output["result_display"] = TablePainter.build(outcome)
            entry.update(output)

    def open_pdf_export_dialog(self):
        """Open the PDF export settings wizard."""
        if not self:
            return
        record = self.sudo()[0]
        return {
            "name":      _("Select orientation of the PDF's result"),
            "type":      "ir.actions.act_window",
            "res_model": "pdf.export.settings",
            "view_mode": "form",
            "target":    "new",
            "context": {
                "default_statement": record.statement,
                "default_source_id": record.id,
            },
        }

    def export_csv(self):
        """Re-execute the statement and return a CSV file download."""
        if not self:
            return
        record = self.sudo()[0]
        if not record.statement:
            raise UserError(_("No SQL statement to export."))
        if record.required_module and not record.module_installed:
            raise UserError(_(
                "This query requires the '%(mod)s' module which is not installed.",
                mod=record.required_module,
            ))
        outcome = SqlRunner(record.env.cr).run(record.statement)
        if not outcome.has_tabular_data:
            raise UserError(_("The query returned no tabular data to export as CSV."))
        buf = io.StringIO()
        writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(outcome.columns)
        writer.writerows(outcome.rows)
        csv_bytes = buf.getvalue().encode("utf-8")
        attachment = self.env["ir.attachment"].create({
            "name":     "query_result.csv",
            "type":     "binary",
            "datas":    base64.b64encode(csv_bytes).decode(),
            "mimetype": "text/csv",
        })
        return {
            "type":   "ir.actions.act_url",
            "url":    "/web/content/{id}/query_result.csv?download=true".format(
                id=attachment.id
            ),
            "target": "new",
        }

    # ------------------------------------------------------------------ #
    #  Internal API used by the PDF report template                       #
    # ------------------------------------------------------------------ #

    def fetch_tabular_data(self, sql_text):
        """Re-execute *sql_text* and return (column_names, data_rows)."""
        outcome = SqlRunner(self.sudo().env.cr).run(sql_text)
        return outcome.columns, outcome.rows
