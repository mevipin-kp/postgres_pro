# Postgres Pro

**Execute PostgreSQL queries directly from the Odoo interface.**

Postgres Pro is an [Odoo](https://www.odoo.com/) application module (v19) that gives authorised users a built-in SQL workbench — write, run, save, and export PostgreSQL queries without ever leaving the browser.

---

## Features

- **SQL Workbench** — Write and execute raw PostgreSQL statements from a clean, in-app editor.
- **Styled Result Tables** — Query results are rendered as colour-coded, scrollable HTML tables with row numbering.
- **50 Pre-loaded Queries** — Ships with 50 commonly-used Odoo backend queries across Users, Contacts, Sales, Inventory, Accounting, HR, ORM internals, and PostgreSQL diagnostics.
- **Module-aware Queries** — Each saved query can declare a required Odoo module (e.g. `sale`, `stock`); queries are locked with a 🔒 badge when their module is not installed.
- **Save & Organise** — Save queries with a description and required-module tag via a dedicated wizard.
- **CSV Export** — Download query results as a `.csv` file in one click.
- **PDF Export** — Print results to PDF with a choice of Landscape or Portrait orientation.
- **Role-based Access** — Controlled by a dedicated security group (`Access Postgres Pro`), auto-granted to System Administrators and ERP Managers.

---

## Tech Stack

| Layer | Details |
|---|---|
| Platform | Odoo 19 (Community / Enterprise) |
| Language | Python 3.10 / 3.11 |
| Database | PostgreSQL 15 / 16 |
| License | AGPL-3 |

---

## Module Structure

```
postgres_pro/
├── __manifest__.py          # Module metadata & data file registration
├── core/
│   └── workbench.py         # Main model — postgres.pro (query CRUD & execution)
├── engine/
│   ├── runner.py            # SqlRunner — executes SQL, returns QueryOutcome
│   └── painter.py           # TablePainter — renders results as styled HTML
├── export/
│   └── settings.py          # PDF export wizard (orientation selection)
├── wizard/
│   ├── save_query_wizard.py # Save Query popup wizard
│   └── save_query_wizard.xml
├── views/
│   └── workbench_views.xml  # Form, list & search views
├── report/
│   └── pdf_report.xml       # QWeb PDF report template
├── security/
│   ├── security.xml         # Security group definitions
│   └── ir.model.access.csv  # Model-level access rights
├── datas/
│   └── data.xml             # 50 pre-loaded sample queries
└── doc/
    └── index.rst            # Module documentation
```

---

## Installation

1. Place (or symlink) the `postgres_pro` folder into your Odoo **addons path**.
2. Restart the Odoo server.
3. Go to **Apps → Update Apps List**.
4. Search for **"Postgres Pro"** and click **Install**.

> For a full step-by-step local setup guide (macOS / Docker), see [`LOCAL_SETUP.md`](LOCAL_SETUP.md).

---

## Usage

1. Open the **Postgres Pro** app from the Odoo home screen.
2. Select a saved query or click **New** to create one.
3. Type your SQL in the statement field, e.g.:
   ```sql
   SELECT version();
   ```
4. Click **Execute** — the result table appears below.
5. Use the toolbar buttons to:
   - **Save Query** — persist the statement with a description.
   - **Export CSV** — download results as a CSV file.
   - **Print PDF** — export results to a styled PDF (Landscape / Portrait).

---

## Security

Access is controlled by the **Access Postgres Pro** security group:

| Role | Access |
|---|---|
| System Administrator | ✅ Auto-granted |
| ERP Manager | ✅ Auto-granted |
| Other users | Must be added to the group manually |

> ⚠️ **Warning:** This module executes raw SQL against the live database. Grant access only to trusted users.

---

## Pre-loaded Queries

The module ships with **50 ready-to-use queries** organised by category:

| Category | Examples |
|---|---|
| Users & Authentication | List internal users, find disabled accounts, show security groups |
| Contacts & Partners | Duplicate emails, missing email addresses, partners by country |
| Sales & CRM | Top customers by revenue, order counts |
| Inventory & Products | Stock levels, product listings |
| Accounting & Invoicing | Invoice summaries, payment status |
| HR & Employees | Employee directories, department breakdowns |
| Technical / ORM | Model introspection, field lookups |
| PostgreSQL Diagnostics | Database version, table sizes, running queries |

Queries that depend on optional modules (e.g. `sale`, `stock`, `account`) are automatically locked until those modules are installed.

---

## Requirements

| Dependency | Version |
|---|---|
| Odoo | 19.0 |
| Python | 3.10 or 3.11 |
| PostgreSQL | 15 or 16 |
| wkhtmltopdf | Required for PDF export |
| Odoo modules | `base` (no other module dependencies) |

---

## License

This module is licensed under the [GNU Affero General Public License v3 (AGPL-3)](https://www.gnu.org/licenses/agpl-3.0.html).

---

## Contributing

Contributions are welcome. Please open an issue or submit a pull request.

