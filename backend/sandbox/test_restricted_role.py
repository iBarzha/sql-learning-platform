from unittest import mock

from django.test import SimpleTestCase

from sandbox import pool
from sandbox.exceptions import DatabaseConnectionError
from sandbox.session_manager import SessionManager, _student_config


class RestrictedRoleTests(SimpleTestCase):
    """Student queries run as the restricted role only. When the role is not configured
    the sandbox refuses to work; it never falls back to the administrative account."""

    def _without(self, key):
        configs = {k: v for k, v in pool.SANDBOX_DATABASES.items() if k != key}
        return mock.patch.object(pool, 'SANDBOX_DATABASES', configs)

    def test_configured_roles_are_returned(self):
        self.assertEqual(_student_config('postgresql').user, 'sandbox_student')
        self.assertEqual(_student_config('mariadb').user, 'sandbox_student')

    def test_missing_role_is_an_error(self):
        with self._without('postgresql_student'):
            with self.assertRaises(DatabaseConnectionError):
                _student_config('postgresql')

    def test_postgresql_session_never_opens_admin_connection_without_role(self):
        manager = SessionManager.__new__(SessionManager)
        with self._without('postgresql_student'), mock.patch('psycopg2.connect') as connect:
            with self.assertRaises(DatabaseConnectionError):
                manager._create_postgresql_session('sbx_test', '', '')
        connect.assert_not_called()

    def test_mariadb_session_never_opens_admin_connection_without_role(self):
        manager = SessionManager.__new__(SessionManager)
        with self._without('mariadb_student'), mock.patch('pymysql.connect') as connect:
            with self.assertRaises(DatabaseConnectionError):
                manager._create_mariadb_session('sbx_test', '', '')
        connect.assert_not_called()
