"""Run with the backend virtualenv after building the frontend. Requires local Chrome."""
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import make_server

import django
from django.conf import settings
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from django.db import connections
from django.urls import path, re_path
from django.utils import timezone
from django.views.static import serve

FRONTEND = Path(__file__).resolve().parents[1]
DIST = FRONTEND / "dist"
sys.path.insert(0, str(FRONTEND.parent / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    if not (DIST / "index.html").exists():
        raise SystemExit("Build the frontend first with npm run build.")
    with TemporaryDirectory(prefix="ticket-e2e-") as temp:
        settings.DATABASES["default"]["NAME"] = str(Path(temp) / "test.sqlite3")
        django.setup()
        from config.urls import urlpatterns as api_routes
        from ticketing.models import Event

        global urlpatterns
        urlpatterns = [
            *api_routes,
            path("", serve, {"path": "index.html", "document_root": DIST}),
            re_path(r"^(?P<path>assets/.+)$", serve, {"document_root": DIST}),
        ]
        settings.ROOT_URLCONF = __name__
        call_command("migrate", verbosity=0, interactive=False)
        from django.contrib.auth import get_user_model
        get_user_model().objects.create_user(username="organiser", password="Admin-walkthrough-42", is_staff=True)
        for code, name, venue in [("JAZZ", "Jazz Night", "Bandra Hall"), ("TALK", "Tech Talk", "Fort Hall")]:
            Event.objects.create(code=code, name=name, venue=venue, category="live",
                                 starts_at=timezone.now() + timedelta(days=2), ticket_price_paise=12550,
                                 available_seats=2)
        try:
            with make_server("127.0.0.1", 0, get_wsgi_application()) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    subprocess.run(["node", "e2e/customer.cjs", f"http://127.0.0.1:{server.server_port}"],
                                   cwd=FRONTEND, check=True, timeout=120)
                finally:
                    server.shutdown()
                    thread.join()
        finally:
            connections.close_all()


if __name__ == "__main__":
    main()
