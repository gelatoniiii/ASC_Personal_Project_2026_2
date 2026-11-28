import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import app as module
from seed_data import seed_demo_data
from werkzeug.datastructures import MultiDict


class AdminGradeTests(unittest.TestCase):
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
        seed_demo_data(self.db, "test-admin-grades-password")
        self.ids = dict(self.db.execute("SELECT email, id FROM users"))
        self.student_id = self.ids["student02@example.test"]
        self.admin_id = self.ids["admin01@example.test"]
        self.enrollment_id = self.db.execute(
            "SELECT id FROM enrollments WHERE user_id = ? ORDER BY id", (self.student_id,)
        ).fetchone()["id"]
        self.detail = f"/admin/students/{self.student_id}"
        self.path = f"{self.detail}/enrollments/{self.enrollment_id}/grade"
        self.client = module.app.test_client()
        self.sign_in(self.admin_id)

    def tearDown(self):
        self.context.pop()
        module.DATABASE = self.original_database
        self.temp.cleanup()

    def sign_in(self, user_id=None, **extra):
        with self.client.session_transaction() as session:
            session.clear()
            if user_id is not None:
                session["user_id"] = user_id
                row = self.db.execute("SELECT auth_version FROM users WHERE id = ?",
                                      (user_id,)).fetchone() if type(user_id) is int and 1 <= user_id <= 2**63 - 1 else None
                session["auth_version"] = row["auth_version"] if row else 0
            session.update(extra)
        self.client.get("/login")
        with self.client.session_transaction() as session:
            self.token = session["csrf_token"]

    def post(self, grade="B0", path=None, **extra):
        return self.client.post(path or self.path, data={
            "csrf_token": self.token, "grade": grade, **extra,
        })

    def assert_rejected(self, response, status, before):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(before, list(self.db.iterdump()))
        with self.client.session_transaction() as session:
            self.assertNotIn("_flashes", session)

    def test_form_has_target_csrf_current_grade_and_allowed_options(self):
        response = self.client.get(self.detail)
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn(f'action="{self.path}"', body)
        self.assertIn('method="post"', body)
        self.assertIn(f'value="{self.token}"', body)
        self.assertIn('value="A+" selected', body)
        for grade in ("A+", "A0", "B+", "B0", "C+", "C0", "D+", "D0", "F"):
            self.assertIn(f'value="{grade}"', body)
        self.assertIn('value=""', body)

    def test_save_changes_only_target_grade_and_confirms_on_detail(self):
        before = {table: [tuple(r) for r in self.db.execute(f"SELECT * FROM {table} ORDER BY 1")]
                  for table in ("users", "profiles", "courses", "enrollments")}
        response = self.post("C+")
        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.location.endswith(self.detail))
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        # Read from a separate connection to verify that the write was committed.
        with closing(sqlite3.connect(module.DATABASE)) as connection:
            self.assertEqual(connection.execute("SELECT grade FROM enrollments WHERE id = ?",
                                               (self.enrollment_id,)).fetchone()[0], "C+")
        for table, rows in before.items():
            after = [tuple(r) for r in self.db.execute(f"SELECT * FROM {table} ORDER BY 1")]
            expected = [(*r[:-1], "C+") if table == "enrollments" and r[0] == self.enrollment_id else r
                        for r in rows]
            self.assertEqual(after, expected)
        body = self.client.get(response.location).get_data(as_text=True)
        self.assertIn("성적을 저장했습니다.", body)
        self.assertIn("<td>C+</td>", body)
        self.assertIn('value="C+" selected', body)
        self.assertNotIn("성적을 저장했습니다.", self.client.get(self.detail).get_data(as_text=True))
        self.sign_in(self.student_id)
        self.assertIn("<td>C+</td>", self.client.get("/me/academic").get_data(as_text=True))

    def test_all_allowed_grades_null_and_same_value(self):
        for grade in ("A+", "A0", "B+", "B0", "C+", "C0", "D+", "D0", "F", "", ""):
            response = self.post(grade)
            self.assertEqual(response.status_code, 303)
            saved = self.db.execute("SELECT grade FROM enrollments WHERE id = ?",
                                    (self.enrollment_id,)).fetchone()["grade"]
            self.assertEqual(saved, grade or None)
        self.assertIn("<td>미입력</td>", self.client.get(self.detail).get_data(as_text=True))

    def test_invalid_missing_and_duplicate_grades_do_not_write(self):
        before = list(self.db.iterdump())
        for grade in ("A", "A-", "a+", " A+", "A+ ", "4.5", "NULL", "미입력", "한글", "F'; DROP TABLE users;--"):
            self.assert_rejected(self.post(grade), 400, before)
        response = self.client.post(self.path, data={"csrf_token": self.token})
        self.assert_rejected(response, 400, before)
        response = self.client.post(self.path, data=MultiDict([
            ("csrf_token", self.token), ("grade", "A+"), ("grade", "F"),
        ]))
        self.assert_rejected(response, 400, before)

    def test_missing_incorrect_and_unicode_csrf_do_not_write(self):
        before = list(self.db.iterdump())
        for token in ("", "invalid", "잘못된토큰", "🔒"):
            self.assert_rejected(self.post(csrf_token=token), 400, before)
        response = self.client.post(self.path, data={"grade": "F"})
        self.assert_rejected(response, 400, before)

    def test_anonymous_and_student_cannot_update_even_with_valid_csrf(self):
        before = list(self.db.iterdump())
        self.sign_in()
        response = self.post()
        self.assert_rejected(response, 302, before)
        self.assertTrue(response.location.endswith("/login"))
        for user_id in (self.student_id, self.ids["student01@example.test"]):
            self.sign_in(user_id, role="admin")
            self.assert_rejected(self.post(role="admin", user_id=self.admin_id), 403, before)

    def test_database_role_change_and_deleted_admin_take_effect(self):
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("student", self.admin_id))
        self.db.commit()
        self.assert_rejected(self.post(), 403, list(self.db.iterdump()))
        self.db.execute("DELETE FROM users WHERE id = ?", (self.admin_id,))
        self.db.commit()
        # Deleted identities clear their session, including its CSRF token.
        self.assert_rejected(self.post(), 400, list(self.db.iterdump()))

    def test_missing_admin_and_invalid_target_ids_do_not_write(self):
        before = list(self.db.iterdump())
        for student_id in (99999, self.admin_id, 0, 2**63):
            path = f"/admin/students/{student_id}/enrollments/{self.enrollment_id}/grade"
            self.assert_rejected(self.post(path=path), 404, before)
        for enrollment_id in (99999, 0, 2**63):
            path = f"{self.detail}/enrollments/{enrollment_id}/grade"
            self.assert_rejected(self.post(path=path), 404, before)

    def test_other_students_enrollment_cannot_be_updated(self):
        other = self.db.execute("SELECT id FROM enrollments WHERE user_id != ? LIMIT 1",
                                (self.student_id,)).fetchone()["id"]
        path = f"{self.detail}/enrollments/{other}/grade"
        self.assert_rejected(self.post(path=path), 404, list(self.db.iterdump()))

    def test_deleted_enrollment_and_target_role_change_do_not_write(self):
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("admin", self.student_id))
        self.db.commit()
        self.assert_rejected(self.post(), 404, list(self.db.iterdump()))
        self.db.execute("UPDATE users SET role = ? WHERE id = ?", ("student", self.student_id))
        self.db.execute("DELETE FROM enrollments WHERE id = ?", (self.enrollment_id,))
        self.db.commit()
        self.assert_rejected(self.post(), 404, list(self.db.iterdump()))
        self.db.execute("DELETE FROM users WHERE id = ?", (self.student_id,))
        self.db.commit()
        self.assert_rejected(self.post(), 404, list(self.db.iterdump()))

    def test_get_cannot_update(self):
        before = list(self.db.iterdump())
        response = self.client.get(self.path, query_string={"grade": "F", "csrf_token": self.token})
        self.assert_rejected(response, 405, before)

    def test_retake_update_does_not_change_other_semester(self):
        student_id = self.ids["student01@example.test"]
        records = self.db.execute(
            "SELECT enrollments.id, grade FROM enrollments JOIN courses ON courses.id = course_id "
            "WHERE user_id = ? AND courses.code = ? ORDER BY semester", (student_id, "CS101")
        ).fetchall()
        self.assertEqual(len(records), 2)
        path = f"/admin/students/{student_id}/enrollments/{records[0]['id']}/grade"
        self.assertEqual(self.post("D0", path=path).status_code, 303)
        self.assertEqual(self.db.execute("SELECT grade FROM enrollments WHERE id = ?",
                                        (records[1]["id"],)).fetchone()["grade"], records[1]["grade"])

    def test_update_error_rolls_back_without_success_message(self):
        self.db.executescript("""
            CREATE TRIGGER reject_grade BEFORE UPDATE OF grade ON enrollments
            BEGIN SELECT RAISE(ABORT, 'test write failure'); END;
        """)
        before = list(self.db.iterdump())
        with self.assertLogs(module.app.logger, level="ERROR"):
            response = self.post()
        self.assert_rejected(response, 503, before)

    def test_saved_value_mismatch_rolls_back(self):
        self.db.executescript("""
            CREATE TRIGGER change_grade AFTER UPDATE OF grade ON enrollments
            WHEN NEW.grade != 'F'
            BEGIN UPDATE enrollments SET grade = 'F' WHERE id = NEW.id; END;
        """)
        self.assert_rejected(self.post(), 409, list(self.db.iterdump()))


if __name__ == "__main__":
    unittest.main()
