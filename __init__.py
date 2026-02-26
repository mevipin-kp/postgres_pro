# Load order: engine (no Odoo deps) → core (model) → export (wizard) → wizard.
from . import engine   # SqlRunner, QueryOutcome, TablePainter
from . import core     # PostgresPro  (_name = "postgres.pro")
from . import export   # PdfExportSettings  (_name = "pdf.export.settings")
from . import wizard   # SaveQueryWizard  (_name = "save.query.wizard")
