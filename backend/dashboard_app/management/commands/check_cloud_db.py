from django.core.management.base import BaseCommand, CommandError
from django.db import connection

class Command(BaseCommand):
    help = "Open a real database connection and execute SELECT 1."
    def handle(self, *args, **options):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
                try:
                    cursor.execute("SELECT VERSION()")
                    version = cursor.fetchone()[0]
                except Exception:
                    version = "version unavailable"
        except Exception as exc:
            raise CommandError(
                f"Database connection failed ({type(exc).__name__}). Check DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT, DB_SSL_CA, TiDB IP allowlist and internet access in backend/.env."
            ) from exc
        self.stdout.write(self.style.SUCCESS(
            f"Database connection successful. Vendor={connection.vendor}; server={version}"
        ))
