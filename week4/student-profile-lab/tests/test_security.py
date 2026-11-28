"""STEP 6: request-level gaps beyond the existing access/grade suites."""
import secrets
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import app as module
from seed_data import seed_demo_data
from werkzeug.security import check_password_hash, generate_password_hash


class SecurityTests(unittest.TestCase):
    def setUp(self):
        from login_limits import LoginLimits
        module.login_limits = LoginLimits()
        self.temp = tempfile.TemporaryDirectory(dir=module.BASE_DIR)
        self.original_database = module.DATABASE
        module.DATABASE = Path(self.temp.name) / "security.sqlite3"
        # Guard before opening a connection or making any request.
        self.assertNotEqual(module.DATABASE.resolve(), self.original_database.resolve())
        self.assertEqual(module.DATABASE.parent, Path(self.temp.name))
        self.context = module.app.app_context()
        self.context.push()
        module.initialize_database()
        self.db = module.get_db()
        self.password = secrets.token_urlsafe(24)
        seed_demo_data(self.db, self.password)
        # Explicit test credential; seeding preserves any pre-existing account hash.
        self.db.execute("UPDATE users SET password_hash = ? WHERE email = ?",
                        (generate_password_hash(self.password), "student01@example.test"))
        self.db.commit()
        self.ids = dict(self.db.execute("SELECT email, id FROM users"))
        self.student = self.ids['student01@example.test']
        self.other = self.ids['student02@example.test']
        self.admin = self.ids['admin01@example.test']
        self.enrollment = self.db.execute(
            'SELECT id FROM enrollments WHERE user_id = ? LIMIT 1', (self.other,)
        ).fetchone()['id']
        self.detail = f'/admin/students/{self.other}'
        self.grade = f'{self.detail}/enrollments/{self.enrollment}/grade'
        self.client = module.app.test_client()

    def tearDown(self):
        self.context.pop()
        module.DATABASE = self.original_database
        self.temp.cleanup()

    def token(self):
        with self.client.session_transaction() as session:
            return session['csrf_token']

    def login(self, email):
        self.client.get('/login')
        response = self.client.post('/login', data={
            'csrf_token': self.token(), 'email': email, 'password': self.password,
            'role': 'admin', 'user_id': self.admin,
        })
        self.assertEqual(response.status_code, 302)
        return response

    def test_deleted_default_student_is_not_recreated_by_request(self):
        self.login('student01@example.test')
        self.db.execute('DELETE FROM users WHERE id = ?', (self.student,))
        self.db.commit()
        before = list(self.db.iterdump())
        response = self.client.get('/me/academic')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith('/login'))
        self.assertEqual(before, list(self.db.iterdump()))
        with self.client.session_transaction() as session:
            self.assertNotIn('user_id', session)

    def test_explicit_cli_seeding_uses_supplied_password_for_every_new_account(self):
        self.db.execute('DELETE FROM users')
        self.db.commit()
        # Web requests must leave an empty account table empty.
        self.assertEqual(self.client.get('/login').status_code, 200)
        self.assertEqual(self.db.execute('SELECT count(*) FROM users').fetchone()[0], 0)
        password = secrets.token_urlsafe(24)
        result = module.app.test_cli_runner().invoke(
            args=['seed-demo'], input=f'{password}\n{password}\n')
        self.assertEqual(result.exit_code, 0)
        self.assertNotIn(password, result.output)
        rows = self.db.execute('SELECT password_hash FROM users').fetchall()
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(check_password_hash(row[0], password) for row in rows))

    def test_out_of_range_session_identity_is_cleared(self):
        before = list(self.db.iterdump())
        for identity in (2**63, -(2**63)-1, 10**100):
            with self.client.session_transaction() as session:
                session.clear()
                session['user_id'] = identity
            response = self.client.get('/me')
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith('/login'))
            with self.client.session_transaction() as session:
                self.assertNotIn('user_id', session)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_student_get_body_query_and_path_cannot_select_another_student(self):
        self.login('student01@example.test')
        before = list(self.db.iterdump())
        for path in ('/me', '/me/academic'):
            response = self.client.get(path, query_string={'user_id': self.other, 'role': 'admin'},
                                       data={'user_id': self.other, 'role': 'admin'})
            self.assertEqual(response.status_code, 200)
            body = response.get_data(as_text=True)
            self.assertIn('student01@example.test', body)
            self.assertNotIn('student02@example.test', body)
            self.assertNotIn('LAB101', body)
            response = self.client.post(path, data={'csrf_token': self.token(),
                                        'user_id': self.other, 'role': 'admin'})
            self.assertEqual(response.status_code, 405)
            self.assertEqual(self.client.get(f'{path}/{self.other}').status_code, 404)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_real_login_logout_blocks_all_protected_routes_and_grade_write(self):
        for email, page in (('student01@example.test', '/me/academic'),
                            ('admin01@example.test', self.detail)):
            self.login(email)
            self.assertEqual(self.client.get(page).status_code, 200)
            old_token = self.token()
            logout = self.client.post('/logout', data={'csrf_token': old_token})
            self.assertEqual(logout.status_code, 302)
            self.assertEqual(logout.headers['Cache-Control'], 'no-store')
            # Logout intentionally changes only the account authentication version.
            before = list(self.db.iterdump())
            with self.client.session_transaction() as session:
                self.assertNotIn('user_id', session)
            for path in ('/me', '/me/academic', '/admin', '/admin/students', self.detail):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.location.endswith('/login'))
                self.assertEqual(response.headers['Cache-Control'], 'no-store')
            response = self.client.post(self.grade, data={'csrf_token': old_token, 'grade': 'F'})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.client.get('/login')
            response = self.client.post(self.grade, data={'csrf_token': self.token(), 'grade': 'F'})
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith('/login'))
            self.assertEqual(before, list(self.db.iterdump()))

    def assert_logged_out_cookie_rejected(self, email, page):
        self.login(email)
        self.assertEqual(self.client.get(page).status_code, 200)
        old_token = self.token()
        cookie_name = module.app.config['SESSION_COOKIE_NAME']
        old_cookie = self.client.get_cookie(cookie_name).value
        self.assertEqual(self.client.post('/logout',
                         data={'csrf_token': old_token}).status_code, 302)
        before = list(self.db.iterdump())

        def replay_client():
            client = module.app.test_client()
            client.set_cookie(cookie_name, old_cookie)
            return client

        # Independent clients keep a rejected response from hiding another replay.
        response = replay_client().get(page)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith('/login'))
        response = replay_client().post(self.grade,
                    data={'csrf_token': old_token, 'grade': 'F'})
        self.assertEqual(response.status_code, 400)
        client = replay_client()
        self.assertEqual(client.get('/login').status_code, 200)
        with client.session_transaction() as current:
            self.assertNotIn('user_id', current)
            new_token = current['csrf_token']
        response = client.post(self.grade, data={'csrf_token': new_token, 'grade': 'F'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith('/login'))
        self.assertEqual(before, list(self.db.iterdump()))
        self.login(email)
        self.assertEqual(self.client.get(page).status_code, 200)
        self.assertEqual(replay_client().get(page).status_code, 302)

    def test_student_logged_out_cookie_replay_is_rejected(self):
        self.assert_logged_out_cookie_rejected('student01@example.test', '/me/academic')

    def test_admin_logged_out_cookie_replay_is_rejected(self):
        self.assert_logged_out_cookie_rejected('admin01@example.test', '/admin/students')

    def test_revocation_survives_new_process_and_revokes_only_same_users_sessions(self):
        cookie_name = module.app.config['SESSION_COOKIE_NAME']

        def authenticated_client(email, page):
            original = self.client
            try:
                self.client = module.app.test_client()
                self.login(email)
                self.assertEqual(self.client.get(page).status_code, 200)
                return (self.client, self.client.get_cookie(cookie_name).value, self.token())
            finally:
                self.client = original

        # A new interpreter has no Python globals from this test process. Keeping
        # the same signing key proves persistence independently of key rotation.
        script = """
import json, sys
from pathlib import Path
import app as module
x = json.load(sys.stdin)
module.DATABASE = Path(x['database'])
module.app.secret_key = x['key']
def client(cookie):
    c = module.app.test_client()
    c.set_cookie(module.app.config['SESSION_COOKIE_NAME'], cookie)
    return c
print(json.dumps([
    client(x['revoked']).get(x['page']).status_code,
    client(x['revoked']).post(x['grade'], data={'csrf_token': x['token'], 'grade': 'F'}).status_code,
    client(x['other']).get('/me/academic').status_code,
]))
"""
        for email, page in (('student01@example.test', '/me/academic'),
                            ('admin01@example.test', '/admin/students')):
            with self.subTest(role=email.split('@')[0]):
                first, cookie, token = authenticated_client(email, page)
                second, _, _ = authenticated_client(email, page)
                other, other_cookie, _ = authenticated_client('student02@example.test', '/me/academic')
                versions = dict(self.db.execute('SELECT id, auth_version FROM users'))
                before_data = {table: [tuple(row) for row in self.db.execute(query)] for table, query in (
                    ('users', 'SELECT id, email, password_hash, role FROM users ORDER BY id'),
                    ('profiles', 'SELECT * FROM profiles ORDER BY user_id'),
                    ('courses', 'SELECT * FROM courses ORDER BY id'),
                    ('enrollments', 'SELECT * FROM enrollments ORDER BY id'))}
                self.assertEqual(first.post('/logout', data={'csrf_token': token}).status_code, 302)
                current_versions = dict(self.db.execute('SELECT id, auth_version FROM users'))
                target = self.ids[email]
                self.assertEqual(current_versions, {uid: v + (uid == target) for uid, v in versions.items()})
                self.assertEqual(second.get(page).status_code, 302)
                self.assertEqual(other.get('/me/academic').status_code, 200)
                before = list(self.db.iterdump())
                result = subprocess.run([sys.executable, '-c', script], cwd=module.BASE_DIR,
                    input=json.dumps({'database': str(module.DATABASE), 'key': module.app.secret_key,
                          'revoked': cookie, 'token': token, 'page': page,
                          'grade': self.grade, 'other': other_cookie}),
                    text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, 'Fresh interpreter validation failed')
                self.assertEqual(json.loads(result.stdout), [302, 400, 200])
                self.assertEqual(before, list(self.db.iterdump()))
                for table, query in (
                    ('users', 'SELECT id, email, password_hash, role FROM users ORDER BY id'),
                    ('profiles', 'SELECT * FROM profiles ORDER BY user_id'),
                    ('courses', 'SELECT * FROM courses ORDER BY id'),
                    ('enrollments', 'SELECT * FROM enrollments ORDER BY id')):
                    self.assertEqual(before_data[table], [tuple(row) for row in self.db.execute(query)])

    def test_logout_failure_does_not_claim_success_or_clear_active_session(self):
        self.login('admin01@example.test')
        self.client.get('/admin')
        self.db.executescript("""
            CREATE TRIGGER reject_revocation BEFORE UPDATE OF auth_version ON users
            BEGIN SELECT RAISE(ABORT, 'temporary write failure'); END;
        """)
        before = list(self.db.iterdump())
        with self.assertLogs(module.app.logger, level='ERROR'):
            response = self.client.post('/logout', data={'csrf_token': self.token()})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(before, list(self.db.iterdump()))
        self.assertEqual(self.client.get('/admin').status_code, 200)

    def test_explicit_auth_migration_preserves_old_data_and_is_idempotent(self):
        # Simulate the current real schema using only this test's temporary DB.
        self.db.execute('ALTER TABLE users DROP COLUMN auth_version')
        self.db.commit()
        before = list(self.db.iterdump())
        rows = {table: [tuple(row) for row in self.db.execute(f'SELECT * FROM {table} ORDER BY 1')]
                for table in ('users', 'profiles', 'courses', 'enrollments')}
        response = self.client.get('/login')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(before, list(self.db.iterdump()))
        runner = module.app.test_cli_runner()
        result = runner.invoke(args=['migrate-auth-version'])
        self.assertEqual(result.exit_code, 0)
        for table in rows:
            query = ('SELECT id, email, password_hash, role FROM users ORDER BY id' if table == 'users'
                     else f'SELECT * FROM {table} ORDER BY 1')
            self.assertEqual(rows[table], [tuple(row) for row in self.db.execute(query)])
        self.assertTrue(all(row[0] == 0 for row in self.db.execute('SELECT auth_version FROM users')))
        backups = list(module.DATABASE.parent.glob('students.backup-auth-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(backups[0])) as backup:
            self.assertEqual(before, list(backup.iterdump()))
        after = list(self.db.iterdump())
        self.assertEqual(runner.invoke(args=['migrate-auth-version']).exit_code, 0)
        self.assertEqual(after, list(self.db.iterdump()))
        self.assertEqual(len(list(module.DATABASE.parent.glob('students.backup-auth-*.sqlite3'))), 1)
        # Pre-upgrade cookies have no version and must require authentication.
        with self.client.session_transaction() as current:
            current['user_id'] = self.admin
        self.assertEqual(self.client.get('/admin').status_code, 302)
        self.login('admin01@example.test')
        self.assertEqual(self.client.get('/admin').status_code, 200)

    def test_sql_payloads_in_password_identity_and_grade_path_do_not_leak_or_write(self):
        payload = "' OR 1=1; DROP TABLE users; --"
        before = list(self.db.iterdump())
        self.client.get('/login')
        response = self.client.post('/login', data={'csrf_token': self.token(),
                                   'email': 'admin01@example.test', 'password': payload})
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as session:
            self.assertNotIn('user_id', session)
        self.login('student01@example.test')
        for path in ('/me', '/me/academic'):
            response = self.client.get(path, query_string={'user_id': payload, 'role': payload})
            self.assertEqual(response.status_code, 200)
            self.assertNotIn(b'student02@example.test', response.data)
        self.login('admin01@example.test')
        self.client.get(self.detail)
        for path in (f'/admin/students/{payload}/enrollments/{self.enrollment}/grade',
                     f'{self.detail}/enrollments/{payload}/grade'):
            response = self.client.post(path, data={'csrf_token': self.token(), 'grade': 'F'})
            self.assertEqual(response.status_code, 404)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_grade_form_identity_cannot_override_path_target(self):
        self.login('admin01@example.test')
        self.client.get(self.detail)
        before = [tuple(r) for r in self.db.execute('SELECT * FROM enrollments ORDER BY id')]
        response = self.client.post(self.grade, query_string={'user_id': self.student, 'grade': 'F'},
            data={'csrf_token': self.token(), 'grade': 'C0', 'user_id': self.student,
                  'student_id': self.student, 'enrollment_id': 99999, 'role': 'student'})
        self.assertEqual(response.status_code, 303)
        after = [tuple(r) for r in self.db.execute('SELECT * FROM enrollments ORDER BY id')]
        self.assertEqual(after, [(*r[:-1], 'C0') if r[0] == self.enrollment else r for r in before])

    def test_sensitive_values_absent_from_responses_cookies_and_error_logs(self):
        self.login('admin01@example.test')
        secret_values = [self.password, module.app.secret_key]
        secret_values += [r[0] for r in self.db.execute('SELECT password_hash FROM users')]
        for path in ('/login', '/me', '/admin', '/admin/students', self.detail, '/missing'):
            response = self.client.get(path)
            rendered = response.get_data(as_text=True) + str(response.headers)
            for value in secret_values:
                self.assertFalse(value in rendered, "Sensitive value appeared in response")
        # Simulate a DB exception containing sensitive data without printing it.
        marker = secrets.token_hex(24)
        self.db.executescript(f"""
            CREATE TRIGGER private_error BEFORE UPDATE OF grade ON enrollments
            BEGIN SELECT RAISE(ABORT, '{marker}'); END;
        """)
        before = list(self.db.iterdump())
        with self.assertLogs(module.app.logger, level='ERROR') as captured:
            response = self.client.post(self.grade, data={'csrf_token': self.token(), 'grade': 'F'})
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(marker, response.get_data(as_text=True))
        self.assertFalse(any(marker in entry for entry in captured.output),
                         'DB exception detail must not be logged')
        self.assertEqual(before, list(self.db.iterdump()))


if __name__ == '__main__':
    unittest.main()
