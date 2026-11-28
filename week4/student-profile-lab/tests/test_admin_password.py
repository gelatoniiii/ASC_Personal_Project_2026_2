"""Password reset checks use random credentials and an isolated SQLite database."""
import getpass
import secrets
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import click
import app as module
from seed_data import seed_demo_data
from werkzeug.security import check_password_hash


class AdminPasswordTests(unittest.TestCase):
    def setUp(self):
        from login_limits import LoginLimits
        module.login_limits = LoginLimits()
        self.temp = tempfile.TemporaryDirectory(dir=module.BASE_DIR)
        self.original_database = module.DATABASE
        module.DATABASE = Path(self.temp.name) / 'students.sqlite3'
        self.assertNotEqual(module.DATABASE.resolve(), self.original_database.resolve())
        self.context = module.app.app_context()
        self.context.push()
        module.initialize_database()
        self.db = module.get_db()
        self.old_password = secrets.token_urlsafe(24)
        self.new_password = secrets.token_urlsafe(24)
        seed_demo_data(self.db, self.old_password)
        self.admin = self.db.execute('SELECT id FROM users WHERE email = ?',
                                    ('admin01@example.test',)).fetchone()[0]
        self.runner = module.app.test_cli_runner()

    def tearDown(self):
        self.context.pop()
        module.DATABASE = self.original_database
        self.temp.cleanup()

    def snapshot(self):
        return {table: [dict(row) for row in self.db.execute(f'SELECT * FROM {table} ORDER BY 1')]
                for table in ('users', 'profiles', 'courses', 'enrollments')}

    def reset(self):
        # Terminal input is simulated only with this randomly generated test password.
        with patch.object(module, '_read_admin_password', return_value=self.new_password):
            return self.runner.invoke(args=['reset-admin-password'])

    def signed_client(self, email, password):
        client = module.app.test_client()
        client.get('/login')
        with client.session_transaction() as session:
            token = session['csrf_token']
        response = client.post('/login', data={'email': email, 'password': password, 'csrf_token': token})
        return client, response

    def test_backup_target_only_update_old_cookies_revoked_and_new_login_works(self):
        admin, response = self.signed_client('admin01@example.test', self.old_password)
        self.assertEqual(response.status_code, 302)
        admin.get('/admin')
        with admin.session_transaction() as session:
            token = session['csrf_token']
        cookie_name = module.app.config['SESSION_COOKIE_NAME']
        cookie = admin.get_cookie(cookie_name).value
        student, response = self.signed_client('student01@example.test', self.old_password)
        self.assertEqual(response.status_code, 302)
        before = self.snapshot()
        result = self.reset()
        self.assertEqual(result.exit_code, 0, 'Reset command failed')
        for private in (self.old_password, self.new_password):
            self.assertFalse(private in result.output, 'Credential appeared in output')
        backups = list(module.DATABASE.parent.glob('students.backup-admin-password-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as backup:
            backup.row_factory = sqlite3.Row
            for table in before:
                self.assertEqual(before[table], [dict(row) for row in backup.execute(f'SELECT * FROM {table} ORDER BY 1')])
            self.assertEqual(backup.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
        after = self.snapshot()
        target = next(row for row in after['users'] if row['id'] == self.admin)
        self.assertTrue(check_password_hash(target['password_hash'], self.new_password))
        self.assertFalse(check_password_hash(target['password_hash'], self.old_password))
        self.assertNotEqual(target['password_hash'], self.new_password)
        for row in before['users']:
            if row['id'] == self.admin:
                row['password_hash'] = target['password_hash']
                row['auth_version'] += 1
        self.assertEqual(before, after)
        for private in (self.old_password, self.new_password, target['password_hash']):
            self.assertFalse(private in result.output, 'Credential appeared in output')
        replay = module.app.test_client()
        replay.set_cookie(cookie_name, cookie)
        self.assertEqual(replay.get('/admin/students').status_code, 302)
        replay.set_cookie(cookie_name, cookie)
        self.assertEqual(replay.post('/admin/students/1/enrollments/1/grade',
                         data={'csrf_token': token, 'grade': 'F'}).status_code, 400)
        self.assertEqual(student.get('/me/academic').status_code, 200)
        _, response = self.signed_client('admin01@example.test', self.old_password)
        self.assertEqual(response.status_code, 200)
        new_client, response = self.signed_client('admin01@example.test', self.new_password)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(new_client.get('/admin/students').status_code, 200)
        self.assertEqual(after, self.snapshot())

    def test_missing_or_non_admin_target_rejected_without_changes(self):
        for role in ('student', None):
            if role:
                self.db.execute('UPDATE users SET role = ? WHERE id = ?', (role, self.admin))
            else:
                self.db.execute('DELETE FROM users WHERE id = ?', (self.admin,))
            self.db.commit()
            before = self.snapshot()
            self.assertNotEqual(self.reset().exit_code, 0)
            self.assertEqual(before, self.snapshot())
            self.assertFalse(list(module.DATABASE.parent.glob('students.backup-admin-password-*.sqlite3')))

    def test_backup_failure_leaves_all_data_and_sessions_unchanged(self):
        before = self.snapshot()
        with patch.object(module, '_backup_admin_reset', side_effect=OSError(self.new_password)):
            result = self.reset()
        self.assertNotEqual(result.exit_code, 0)
        self.assertFalse(self.new_password in result.output, 'Exception detail leaked')
        self.assertEqual(before, self.snapshot())

    def test_update_failure_rolls_back_and_preserves_backup(self):
        self.db.executescript("""
            CREATE TRIGGER reject_password BEFORE UPDATE OF password_hash ON users
            BEGIN SELECT RAISE(ABORT, 'temporary test failure'); END;
        """)
        before = list(self.db.iterdump())
        self.assertNotEqual(self.reset().exit_code, 0)
        self.assertEqual(before, list(self.db.iterdump()))
        self.assertEqual(len(list(module.DATABASE.parent.glob('students.backup-admin-password-*.sqlite3'))), 1)

    def test_unexpected_other_data_change_rolls_back(self):
        self.db.executescript("""
            CREATE TRIGGER change_other_data AFTER UPDATE OF password_hash ON users
            BEGIN UPDATE enrollments SET grade = 'F'; END;
        """)
        before = list(self.db.iterdump())
        self.assertNotEqual(self.reset().exit_code, 0)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_missing_database_is_not_created(self):
        original = module.DATABASE
        module.DATABASE = Path(self.temp.name) / 'missing.sqlite3'
        try:
            with patch.object(module, '_read_admin_password') as prompt:
                result = self.runner.invoke(args=['reset-admin-password'])
            self.assertNotEqual(result.exit_code, 0)
            prompt.assert_not_called()
            self.assertFalse(module.DATABASE.exists())
        finally:
            module.DATABASE = original

    def test_password_arguments_and_redirected_input_are_rejected(self):
        before = self.snapshot()
        result = self.runner.invoke(args=['reset-admin-password'], input='')
        self.assertNotEqual(result.exit_code, 0)
        result = self.runner.invoke(args=['reset-admin-password', '--password'])
        self.assertNotEqual(result.exit_code, 0)
        self.assertEqual(before, self.snapshot())
        self.assertFalse(list(module.DATABASE.parent.glob('students.backup-admin-password-*.sqlite3')))

    def test_hidden_prompt_requires_matching_nonempty_password_and_no_echo_fallback(self):
        for values in (('', ''), ('   ', '   '), (self.new_password, self.old_password)):
            with patch.object(module.sys.stdin, 'isatty', return_value=True), patch.object(module.getpass, 'getpass', side_effect=values):
                with self.assertRaises(click.ClickException):
                    module._read_admin_password()
        with patch.object(module.sys.stdin, 'isatty', return_value=True), patch.object(module.getpass, 'getpass', side_effect=getpass.GetPassWarning()):
            with self.assertRaises(click.ClickException):
                module._read_admin_password()
        with patch.object(module.sys.stdin, 'isatty', return_value=True), patch.object(module.getpass, 'getpass', side_effect=[self.new_password]*2):
            self.assertEqual(module._read_admin_password(), self.new_password)


if __name__ == '__main__':
    unittest.main()
