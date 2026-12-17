# trace: DES-001, DES-009
"""WSGI エントリポイント（gunicorn から起動する）。"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
