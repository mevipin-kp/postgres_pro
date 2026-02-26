"""
settings.py — Transient model that captures page-orientation preference
before triggering the PDF report action.

Responsibilities:
  1. Show a re-execution warning until the user acknowledges it.
  2. Capture Landscape / Portrait choice.
  3. Apply the choice to the shared paper format and fire the report.
"""
from odoo import fields, models, _

_PAGE_FORMAT_LABELS = {
    "landscape": "Landscape",
    "portrait":  "Portrait",
}


class PdfExportSettings(models.TransientModel):
    """Wizard that collects page-orientation preference and fires the PDF report."""

    _name        = "pdf.export.settings"
    _description = "PDF Export Settings"

    # ------------------------------------------------------------------ #
    #  Fields                                                              #
    # ------------------------------------------------------------------ #

    page_layout = fields.Selection(
        selection=[
            ("landscape", "Landscape"),
            ("portrait",  "Portrait"),
        ],
        string="Page orientation",
        default="landscape",
    )
    statement  = fields.Text(string="Query")
    source_id  = fields.Many2one("postgres.pro", string="Query origin")
    acknowledged = fields.Boolean(string="I understand")

    warning_notice = fields.Html(
        string="Warning",
        compute="_compute_warning_notice",
        sanitize=False,
    )

    # ------------------------------------------------------------------ #
    #  Computed                                                            #
    # ------------------------------------------------------------------ #

    def _compute_warning_notice(self):
        msg = _(
            "This export will <strong>re-execute the SQL statement once more</strong> "
            "against the live database to fetch the data for printing.<br/>"
            "If your query contains <strong>CREATE</strong>, <strong>UPDATE</strong>, "
            "or <strong>DELETE</strong> without a <strong>RETURNING</strong> clause, "
            "it will be executed again but may not produce a printable table.<br/>"
            "For safe exports, use a <strong>SELECT</strong> statement."
        )
        for rec in self:
            rec.warning_notice = msg

    # ------------------------------------------------------------------ #
    #  Actions                                                             #
    # ------------------------------------------------------------------ #

    def confirm_and_print(self):
        """Apply orientation and trigger the PDF report."""
        if not self:
            return
        session   = self.sudo()[0]
        report_ref = self.env.ref("postgres_pro.action_export_pdf")
        label     = _PAGE_FORMAT_LABELS.get(session.page_layout, "Landscape")
        report_ref.paperformat_id.orientation = label

        return report_ref.report_action(session.source_id)
