import secrets
import tempfile
import unittest
from pathlib import Path

import app as module
from werkzeug.security import generate_password_hash


class AccessTests(unittest.TestCase):
    def setUp(self):
        from login_limits import LoginLimits
        module.login_limits = LoginLimits()
        self.temp = tempfile.TemporaryDirectory(dir=module.BASE_DIR)
        self.original_database = module.DATABASE
        module.DATABASE = Path(self.temp.name) / "students.sqlite3"
        self.context = module.app.app_context()
        self.context.push()
        module.initialize_database()
        self.db = module.get_db()
        self.password = secrets.token_urlsafe(20)
        password_hash = generate_password_hash(self.password)
        # Initial student is an explicit temporary fixture, not a request side effect.
        self.db.execute(
            "INSERT INTO users (id, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (1, "student01@example.test", password_hash, "student"),
        )
        self.db.execute(
            "INSERT INTO profiles (user_id, display_name, department, phone) VALUES (?, ?, ?, ?)",
            (1, "김가상", "컴퓨터학부 (가상 데이터)", "010-0000-0001"),
        )
        self.db.commit()
        self.ids = {"student": 1}
        for email, role in (("other@example.test", "student"), ("admin@example.test", "admin")):
            cursor = self.db.execute(
                "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                (email, password_hash, role),
            )
            self.ids[email] = cursor.lastrowid
            self.db.execute(
                "INSERT INTO profiles (user_id, display_name, department, phone) VALUES (?, ?, ?, ?)",
                (cursor.lastrowid, email, "가상 학과", "010-0000-0000"),
            )
        self.db.commit()
        self.client = module.app.test_client()

    def tearDown(self):
        self.context.pop()
        module.DATABASE = self.original_database
        self.temp.cleanup()

    def sign_in(self, user_id, **extra):
        # Simulate a legitimately signed identity, not a client-supplied URL ID.
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = user_id
            row = self.db.execute("SELECT auth_version FROM users WHERE id = ?",
                                  (user_id,)).fetchone() if type(user_id) is int and 1 <= user_id <= 2**63 - 1 else None
            session["auth_version"] = row["auth_version"] if row else 0
            session.update(extra)

    def test_anonymous_protected_pages(self):
        for path in ("/me", "/admin"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith("/login"))
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_history_guard_headers_and_post_logout_server_responses(self):
        guard = b'/static/history-privacy.js'
        self.assertNotIn(guard, self.client.get('/login').data)
        for email, paths in (
            ('other@example.test', ('/me', '/me/academic')),
            ('admin@example.test', ('/admin', '/admin/students', '/admin/students/1')),
        ):
            self.client.get('/login')
            with self.client.session_transaction() as current:
                token = current['csrf_token']
            response = self.client.post('/login', data={
                'email': email, 'password': self.password, 'csrf_token': token,
            })
            self.assertEqual(response.status_code, 302)
            for path in paths:
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers['Cache-Control'], 'no-store')
                self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
                self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
                self.assertEqual(response.headers['Referrer-Policy'], 'same-origin')
                self.assertIn(guard, response.data)
            with self.client.session_transaction() as current:
                token = current['csrf_token']
            self.assertEqual(self.client.post('/logout', data={'csrf_token': token}).status_code, 302)
            before = list(self.db.iterdump())
            for path in paths:
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.location.endswith('/login'))
                self.assertEqual(response.headers['Cache-Control'], 'no-store')
                self.assertNotIn(email.encode(), response.data)
            self.assertEqual(before, list(self.db.iterdump()))
        with self.client.get('/static/history-privacy.js') as asset:
            self.assertEqual(asset.status_code, 200)
            self.assertIn(b'event.persisted', asset.data)
        self.assertNotIn(guard, self.client.get('/login').data)

    def test_student_cannot_forge_role_or_identity(self):
        self.sign_in(self.ids["student"], role="admin")
        response = self.client.get(f"/admin?role=admin&user_id={self.ids['admin@example.test']}")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertNotIn(b"admin@example.test", response.data)
        response = self.client.get(f"/me?user_id={self.ids['other@example.test']}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"student01@example.test", response.data)
        self.assertNotIn(b"other@example.test", response.data)
        self.assertNotIn(b"/admin", response.data)

    def test_admin_access_without_profile(self):
        admin_id = self.ids["admin@example.test"]
        self.db.execute("DELETE FROM profiles WHERE user_id = ?", (admin_id,))
        self.db.commit()
        self.sign_in(admin_id)
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"admin@example.test", response.data)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertTrue(self.client.get("/").location.endswith("/admin"))

    def test_database_role_changes_apply_next_request(self):
        admin_id = self.ids["admin@example.test"]
        self.sign_in(admin_id, role="admin")
        self.assertEqual(self.client.get("/admin").status_code, 200)
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("student", admin_id))
        self.db.commit()
        self.assertEqual(self.client.get("/admin").status_code, 403)
        self.assertTrue(self.client.get("/").location.endswith("/me"))
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("admin", admin_id))
        self.db.commit()
        self.assertEqual(self.client.get("/admin").status_code, 200)

    def test_deleted_user_session_is_cleared(self):
        admin_id = self.ids["admin@example.test"]
        self.sign_in(admin_id)
        self.db.execute("DELETE FROM users WHERE id = ?", (admin_id,))
        self.db.commit()
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_missing_or_malformed_identity_is_rejected(self):
        for user_id in (99999, "1", [1], True):
            self.sign_in(user_id)
            self.assertTrue(self.client.get("/me").location.endswith("/login"))
            with self.client.session_transaction() as session:
                self.assertNotIn("user_id", session)

    def test_login_uses_database_role(self):
        for email, destination in (("other@example.test", "/me"), ("admin@example.test", "/admin")):
            self.client.get("/login")
            with self.client.session_transaction() as session:
                token = session["csrf_token"]
            response = self.client.post("/login", data={
                "email": email, "password": self.password, "csrf_token": token,
                "role": "admin", "user_id": self.ids["admin@example.test"],
            })
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith(destination))
            with self.client.session_transaction() as session:
                self.assertEqual(session["user_id"], self.ids[email])
                self.assertNotIn("role", session)

    def test_admin_logout_csrf_and_access(self):
        self.sign_in(self.ids["admin@example.test"])
        self.client.get("/admin")
        self.assertEqual(self.client.post("/logout").status_code, 400)
        self.assertEqual(self.client.get("/admin").status_code, 200)
        with self.client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(self.client.post("/logout", data={"csrf_token": token}).status_code, 302)
        for path in ("/me", "/admin"):
            response = self.client.get(path)
            self.assertTrue(response.location.endswith("/login"))
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_invalid_csrf_is_rejected_without_server_error(self):
        self.sign_in(self.ids["admin@example.test"])
        self.client.get("/admin")
        for token in ("wrong-token", "잘못된토큰", "🔒"):
            response = self.client.post("/logout", data={"csrf_token": token})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertEqual(self.client.get("/admin").status_code, 200)

    def test_invalid_login_and_sql_input_do_not_authenticate(self):
        for email in ("admin@example.test", "' OR 1=1 --"):
            self.client.get("/login")
            with self.client.session_transaction() as session:
                token = session["csrf_token"]
            response = self.client.post("/login", data={
                "email": email, "password": "incorrect-password", "csrf_token": token,
            })
            self.assertEqual(response.status_code, 200)
            self.assertIn("이메일 또는 비밀번호를 확인해 주세요.", response.get_data(as_text=True))
            with self.client.session_transaction() as session:
                self.assertNotIn("user_id", session)
            self.assertTrue(self.client.get("/admin").location.endswith("/login"))

    def test_login_clears_old_session_and_csrf_token(self):
        self.client.get("/login")
        with self.client.session_transaction() as session:
            old_token = session["csrf_token"]
            session["role"] = "admin"
        response = self.client.post("/login", data={
            "email": "admin@example.test", "password": self.password,
            "csrf_token": old_token,
        })
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertEqual(dict(session), {"user_id": self.ids["admin@example.test"], "auth_version": 0})
        self.client.get("/admin")
        with self.client.session_transaction() as session:
            self.assertNotEqual(session["csrf_token"], old_token)
        self.assertEqual(self.client.post("/logout", data={"csrf_token": old_token}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
