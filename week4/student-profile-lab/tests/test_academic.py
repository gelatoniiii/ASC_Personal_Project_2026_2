import sqlite3
import tempfile
import unittest
from pathlib import Path

import app as module
from seed_data import seed_demo_data


class AcademicTests(unittest.TestCase):
    def setUp(self):
        from login_limits import LoginLimits
        module.login_limits = LoginLimits()
        self.temp = tempfile.TemporaryDirectory()
        self.original_database = module.DATABASE
        module.DATABASE = Path(self.temp.name) / "students.sqlite3"
        self.context = module.app.app_context()
        self.context.push()
        module.initialize_database()
        self.db = module.get_db()
        seed_demo_data(self.db, "test-academic-password")
        self.ids = dict(self.db.execute("SELECT email, id FROM users"))
        self.client = module.app.test_client()

    def tearDown(self):
        self.context.pop()
        module.DATABASE = self.original_database
        self.temp.cleanup()

    def sign_in(self, user_id, **extra):
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = user_id
            row = self.db.execute("SELECT auth_version FROM users WHERE id = ?",
                                  (user_id,)).fetchone() if type(user_id) is int and 1 <= user_id <= 2**63 - 1 else None
            session["auth_version"] = row["auth_version"] if row else 0
            session.update(extra)

    def test_anonymous_redirects_to_login(self):
        response = self.client.get("/me/academic")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))

    def test_own_courses_retake_and_missing_grade(self):
        self.sign_in(self.ids["student01@example.test"])
        response = self.client.get("/me/academic")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body.count("<td>CS101</td>"), 2)
        for value in ("2025-2", "2026-1", "2026-2", "CS202", "A0", "B+", "미입력"):
            self.assertIn(value, body)
        self.assertNotIn("LAB101", body)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_query_and_session_role_cannot_change_identity(self):
        self.sign_in(self.ids["student01@example.test"], role="admin")
        response = self.client.get("/me/academic", query_string={
            "user_id": self.ids["student02@example.test"], "role": "admin"})
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("student01@example.test", body)
        self.assertNotIn("student02@example.test", body)
        self.assertNotIn("LAB101", body)
        self.assertEqual(self.client.get("/me/academic/2").status_code, 404)

    def test_empty_courses(self):
        self.db.execute("DELETE FROM enrollments WHERE user_id = ?",
                        (self.ids["student01@example.test"],))
        self.db.commit()
        self.sign_in(self.ids["student01@example.test"])
        response = self.client.get("/me/academic")
        self.assertEqual(response.status_code, 200)
        self.assertIn("등록된 수강 내역이 없습니다.", response.get_data(as_text=True))

    def test_admin_cannot_use_student_route_and_role_change_applies(self):
        student_id = self.ids["student01@example.test"]
        self.sign_in(student_id)
        self.assertEqual(self.client.get("/me/academic").status_code, 200)
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("admin", student_id))
        self.db.commit()
        self.assertEqual(self.client.get("/me/academic").status_code, 403)
        self.sign_in(self.ids["admin01@example.test"], role="student")
        self.assertEqual(self.client.get("/me/academic").status_code, 403)

    def test_deleted_user_loses_access(self):
        user_id = self.ids["student02@example.test"]
        self.sign_in(user_id)
        self.db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        self.db.commit()
        response = self.client.get("/me/academic")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))

    def test_read_preserves_all_data_and_schema(self):
        before = list(self.db.iterdump())
        self.sign_in(self.ids["student01@example.test"])
        self.assertEqual(self.client.get("/me/academic").status_code, 200)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_profile_link_and_escaped_course_title(self):
        self.sign_in(self.ids["student01@example.test"])
        self.assertIn('/me/academic', self.client.get("/me").get_data(as_text=True))
        self.db.execute("UPDATE courses SET title = ? WHERE code = ?", ("<script>alert(1)</script>", "CS101"))
        self.db.commit()
        body = self.client.get("/me/academic").get_data(as_text=True)
        self.assertIn("&lt;script&gt;", body)
        self.assertNotIn("<script>", body)

    def test_valid_csrf_post_is_not_allowed(self):
        self.sign_in(self.ids["student01@example.test"])
        self.client.get("/me/academic")
        with self.client.session_transaction() as session:
            token = session["csrf_token"]
        response = self.client.post("/me/academic", data={"csrf_token": token})
        self.assertEqual(response.status_code, 405)


if __name__ == "__main__":
    unittest.main()
