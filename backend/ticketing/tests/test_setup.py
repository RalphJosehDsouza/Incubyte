from django.db import connection
from django.test import TestCase


class DatabaseSetupTests(TestCase):
    def test_auth_migration_created_user_table(self):
        self.assertIn("auth_user", connection.introspection.table_names())
