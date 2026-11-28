"""Isolated student password reset regression checks."""
import sqlite3
from contextlib import closing
import unittest
from unittest.mock import patch
import app as module
import test_admin_password as fixtures
from werkzeug.security import check_password_hash

class StudentPasswordTests(unittest.TestCase):
    setUp = fixtures.AdminPasswordTests.setUp
    tearDown = fixtures.AdminPasswordTests.tearDown
    snapshot = fixtures.AdminPasswordTests.snapshot
    signed_client = fixtures.AdminPasswordTests.signed_client

    def reset(self):
        with patch.object(module, '_read_admin_password', return_value=self.new_password):
            return self.runner.invoke(args=['reset-student-passwords'])

    def test_success_preservation_backup_and_sessions(self):
        clients = [self.signed_client(e, self.old_password)[0] for e in module.STUDENT_RESET_EMAILS]
        admin = self.signed_client('admin01@example.test', self.old_password)[0]
        before = self.snapshot()
        result = self.reset()
        self.assertEqual(result.exit_code, 0, 'Reset failed')
        backups = list(module.DATABASE.parent.glob('students.backup-student-password-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as saved:
            saved.row_factory = sqlite3.Row
            for table, rows in before.items():
                self.assertTrue(rows == [dict(r) for r in saved.execute(f'SELECT * FROM {table} ORDER BY 1')])
        after = self.snapshot()
        hashes = []
        for row in after['users']:
            if row['email'] in module.STUDENT_RESET_EMAILS:
                self.assertTrue(check_password_hash(row['password_hash'], self.new_password))
                self.assertFalse(check_password_hash(row['password_hash'], self.old_password))
                hashes.append(row['password_hash'])
                for old in before['users']:
                    if old['id'] == row['id']:
                        old['password_hash'] = row['password_hash']
                        old['auth_version'] += 1
        self.assertTrue(before == after)
        self.assertEqual(len(set(hashes)), 4)
        for value in [self.old_password, self.new_password] + hashes:
            self.assertFalse(value in result.output, 'Credential leaked')
        for email, client in zip(module.STUDENT_RESET_EMAILS, clients):
            self.assertEqual(client.get('/me/academic').status_code, 302)
            new, response = self.signed_client(email, self.new_password)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(new.get('/me/academic').status_code, 200)
        self.assertEqual(admin.get('/admin/students').status_code, 200)

    def test_missing_and_wrong_role(self):
        for role in ('admin', None):
            if role:
                self.db.execute('UPDATE users SET role=? WHERE email=?', (role, module.STUDENT_RESET_EMAILS[-1]))
            else:
                self.db.execute('DELETE FROM users WHERE email=?', (module.STUDENT_RESET_EMAILS[-1],))
            self.db.commit()
            before = self.snapshot()
            self.assertNotEqual(self.reset().exit_code, 0)
            self.assertTrue(before == self.snapshot())

    def test_late_failure_and_unexpected_change_roll_back(self):
        for body in ("SELECT RAISE(ABORT, 'test');", "UPDATE profiles SET department='test';"):
            self.db.executescript('CREATE TRIGGER reset_guard AFTER UPDATE OF password_hash ON users WHEN NEW.id=4 BEGIN '+body+' END;')
            before = list(self.db.iterdump())
            self.assertNotEqual(self.reset().exit_code, 0)
            self.assertTrue(before == list(self.db.iterdump()))
            self.db.execute('DROP TRIGGER reset_guard')
            self.db.commit()

    def test_backup_and_hash_verification_failures(self):
        for name, kw in [('_backup_admin_reset', {'side_effect': OSError('test')}), ('check_password_hash', {'return_value': False})]:
            before = self.snapshot()
            with patch.object(module, name, **kw):
                self.assertNotEqual(self.reset().exit_code, 0)
            self.assertTrue(before == self.snapshot())

    def test_nonterminal_and_option_rejected(self):
        before = self.snapshot()
        for args in (['reset-student-passwords'], ['reset-student-passwords', '--password']):
            self.assertNotEqual(self.runner.invoke(args=args, input='').exit_code, 0)
        self.assertTrue(before == self.snapshot())
