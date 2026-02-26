{
        'name': 'Postgres Pro',
        'description': 'Execute PostgreSQL queries directly from the Odoo interface',
        'author': 'Postgres Pro',
        'depends': ['base'],
        'application': True,
        'version': '19.0.0.1',
        'license': 'AGPL-3',
        'support': '',
        'website': '',
        'installable': True,
        'data': [
            'security/security.xml',
            'security/ir.model.access.csv',
            'views/workbench_views.xml',
            'wizard/export_dialog.xml',
            'wizard/save_query_wizard.xml',
            'report/pdf_report.xml',
            'datas/data.xml',
        ],
        'images': ['static/description/banner.gif']
}
