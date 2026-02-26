"""
save_query_wizard.py — Transient wizard that pops up when the user clicks
"Save Query" on the workbench editor.  Collects description, required module,
and (pre-filled) SQL, then persists a new postgres.pro record.
"""
from odoo import fields, models, _
from odoo.exceptions import UserError


class SaveQueryWizard(models.TransientModel):
    _name = "save.query.wizard"
    _description = "Save Query Wizard"

    # Pre-filled from the editor; user can still edit here
    statement = fields.Text(
        string="SQL Statement",
        required=True,
    )
    annotation = fields.Char(
        string="Description",
        required=True,
        help="A short, meaningful name for this query.",
    )
    required_module = fields.Char(
        string="Required Module",
        help="Odoo technical module name this query needs "
             "(e.g. sale, stock, account). Leave blank for base-only queries.",
    )

    def action_save(self):
        """Persist the query and open the saved record in the form view."""
        self.ensure_one()
        if not self.statement or not self.statement.strip():
            raise UserError(_("Please enter a SQL statement before saving."))

        record = self.env["postgres.pro"].create({
            "statement":       self.statement.strip(),
            "annotation":      self.annotation.strip(),
            "required_module": (self.required_module or "").strip() or False,
        })

        return {
            "type":      "ir.actions.act_window",
            "name":      _("Postgres Pro"),
            "res_model": "postgres.pro",
            "view_mode": "form",
            "res_id":    record.id,
            "target":    "current",
        }

