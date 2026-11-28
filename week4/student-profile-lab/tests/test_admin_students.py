import tempfile
import unittest
from pathlib import Path

import app as module
from seed_data import seed_demo_data


class AdminStudentTests(unittest.TestCase):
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
        seed_demo_data(self.db, "test-admin-students-password")
        self.ids = dict(self.db.execute("SELECT email, id FROM users"))
        self.student_id = self.ids["student01@example.test"]
        self.admin_id = self.ids["admin01@example.test"]
        self.detail = f"/admin/students/{self.student_id}"
        self.paths = ("/admin/students", self.detail)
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

    def test_anonymous_redirect_and_student_role_forgery(self):
        for path in self.paths:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith("/login"))
            self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.sign_in(self.student_id, role="admin")
        for path in (*self.paths, f"/admin/students/{self.ids['student02@example.test']}"):
            response = self.client.get(path, query_string={"role": "admin", "user_id": self.admin_id})
            self.assertEqual(response.status_code, 403)
            self.assertNotIn(b"student02@example.test", response.data)
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_all_students_and_navigation_without_password_disclosure(self):
        self.sign_in(self.admin_id)
        self.assertIn('href="/admin/students"', self.client.get("/admin").get_data(as_text=True))
        response = self.client.get("/admin/students")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        for number in range(1, 5):
            email = f"student{number:02}@example.test"
            self.assertIn(email, body)
            self.assertIn(f'href="/admin/students/{self.ids[email]}"', body)
        self.assertNotIn("admin01@example.test", body)
        for row in self.db.execute("SELECT password_hash FROM users"):
            self.assertNotIn(row["password_hash"], body)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_target_profile_courses_semesters_and_missing_grade(self):
        self.sign_in(self.admin_id)
        response = self.client.get(self.detail, query_string={"user_id": self.ids["student02@example.test"]})
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        for value in ("student01@example.test", "김가상", "010-0000-0001", "컴퓨터학부", "CS202", "A0", "B+", "미입력"):
            self.assertIn(value, body)
        self.assertEqual(body.count("<td>CS101</td>"), 2)
        self.assertLess(body.index("2026-2"), body.index("2026-1"))
        self.assertLess(body.index("2026-1"), body.index("2025-2"))
        self.assertNotIn("LAB101", body)
        self.assertNotIn("student02@example.test", body)
        self.assertIn('href="/admin/students"', body)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        for row in self.db.execute("SELECT password_hash FROM users"):
            self.assertNotIn(row["password_hash"], body)

    def test_other_student_has_own_records(self):
        self.sign_in(self.admin_id)
        response = self.client.get(f"/admin/students/{self.ids['student02@example.test']}")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        for value in ("student02@example.test", "이가상", "LAB101", "A+"):
            self.assertIn(value, body)
        self.assertNotIn("student01@example.test", body)
        self.assertNotIn("CS202", body)

    def test_invalid_missing_and_admin_targets_return_404(self):
        self.sign_in(self.admin_id)
        for target in ("99999", "0", "-1", "abc", "1%20OR%201=1", str(2**63), str(self.admin_id)):
            response = self.client.get(f"/admin/students/{target}")
            self.assertEqual(response.status_code, 404)
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_missing_profile_is_included_and_courses_remain_visible(self):
        self.db.execute("DELETE FROM profiles WHERE user_id = ?", (self.student_id,))
        self.db.commit()
        self.sign_in(self.admin_id)
        response = self.client.get("/admin/students")
        self.assertEqual(response.status_code, 200)
        self.assertIn("student01@example.test", response.get_data(as_text=True))
        self.assertIn("미등록", response.get_data(as_text=True))
        response = self.client.get(self.detail)
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("등록된 프로필이 없습니다.", body)
        self.assertIn("CS101", body)

    def test_empty_enrollments(self):
        self.db.execute("DELETE FROM enrollments WHERE user_id = ?", (self.student_id,))
        self.db.commit()
        self.sign_in(self.admin_id)
        response = self.client.get(self.detail)
        self.assertEqual(response.status_code, 200)
        self.assertIn("등록된 수강 내역이 없습니다.", response.get_data(as_text=True))

    def test_empty_student_list(self):
        # Keep the built-in demo account so request initialization does not re-add it.
        self.db.execute("UPDATE users SET role = ? WHERE role = ?", ("admin", "student"))
        self.db.commit()
        self.sign_in(self.admin_id)
        response = self.client.get("/admin/students")
        self.assertEqual(response.status_code, 200)
        self.assertIn("등록된 학생이 없습니다.", response.get_data(as_text=True))

    def test_role_change_deleted_admin_and_target_are_checked_again(self):
        self.sign_in(self.admin_id, role="admin")
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("student", self.admin_id))
        self.db.commit()
        for path in self.paths:
            self.assertEqual(self.client.get(path).status_code, 403)
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("admin", self.admin_id))
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("admin", self.student_id))
        self.db.commit()
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.db.execute("DELETE FROM users WHERE id = ?", (self.student_id,))
        self.db.commit()
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.db.execute("DELETE FROM users WHERE id = ?", (self.admin_id,))
        self.db.commit()
        for path in self.paths:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith("/login"))

    def test_html_escaping(self):
        payload = '<script>alert("test")</script>'
        self.db.execute("UPDATE profiles SET display_name = ?, department = ?, phone = ? WHERE user_id = ?",
                        (payload, payload, payload, self.student_id))
        self.db.execute("UPDATE courses SET title = ? WHERE code = ?", (payload, "CS101"))
        self.db.execute("UPDATE enrollments SET grade = ? WHERE user_id = ?", (payload, self.student_id))
        self.db.commit()
        self.sign_in(self.admin_id)
        for path in self.paths:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            body = response.get_data(as_text=True)
            self.assertIn("&lt;script&gt;", body)
            self.assertNotIn("<script>", body)

    def test_read_only_routes_preserve_schema_and_data(self):
        self.sign_in(self.admin_id)
        before = list(self.db.iterdump())
        for path in self.paths:
            self.assertEqual(self.client.get(path).status_code, 200)
            with self.client.session_transaction() as session:
                token = session["csrf_token"]
            response = self.client.post(path, data={"csrf_token": token, "grade": "F"})
            self.assertEqual(response.status_code, 405)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_logout_blocks_both_pages(self):
        self.sign_in(self.admin_id)
        self.client.get(self.detail)
        with self.client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(self.client.post("/logout", data={"csrf_token": token}).status_code, 302)
        for path in self.paths:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith("/login"))
            self.assertEqual(response.headers["Cache-Control"], "no-store")


if __name__ == "__main__":
    unittest.main()
