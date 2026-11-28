import secrets
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import app as module
from seed_data import seed_demo_data
from werkzeug.security import check_password_hash, generate_password_hash


class DatabaseTests(unittest.TestCase):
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
        self.password = secrets.token_urlsafe(24)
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

    def tearDown(self):
        self.context.pop()
        module.DATABASE = self.original_database
        self.temp.cleanup()

    def seed(self):
        seed_demo_data(self.db, "temporary-test-password")

    def counts(self):
        return tuple(self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                     for table in ("users", "profiles", "courses", "enrollments"))

    def test_seed_counts_passwords_and_integrity(self):
        self.seed()
        self.assertEqual(self.counts(), (5, 5, 5, 12))
        self.assertEqual(self.db.execute("SELECT count(*) FROM users WHERE role = 'student'").fetchone()[0], 4)
        self.assertEqual(self.db.execute("SELECT count(*) FROM users WHERE role = 'admin'").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM enrollments WHERE grade IS NULL").fetchone()[0], 5)
        self.assertEqual(len(self.db.execute("SELECT DISTINCT semester FROM enrollments").fetchall()), 3)
        self.assertTrue(all(row["email"].endswith("@example.test") for row in self.db.execute("SELECT email FROM users")))
        account = self.db.execute("SELECT password_hash FROM users WHERE email = ?", ("admin01@example.test",)).fetchone()
        self.assertTrue(check_password_hash(account[0], "temporary-test-password"))
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_rerun_preserves_existing_data(self):
        self.seed()
        self.db.execute("UPDATE profiles SET display_name = ? WHERE user_id = 1", ("기존 이름",))
        self.db.execute("UPDATE enrollments SET grade = ? WHERE id = 1", ("C+",))
        self.db.commit()
        before = {table: [tuple(row) for row in self.db.execute(f"SELECT * FROM {table} ORDER BY 1")]
                  for table in ("users", "profiles", "courses", "enrollments")}
        module.initialize_database()
        self.seed()
        after = {table: [tuple(row) for row in self.db.execute(f"SELECT * FROM {table} ORDER BY 1")]
                 for table in before}
        self.assertEqual(before, after)

    def test_duplicate_and_foreign_key_constraints(self):
        self.seed()
        row = self.db.execute("SELECT * FROM enrollments LIMIT 1").fetchone()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO enrollments (user_id, course_id, semester) VALUES (?, ?, ?)",
                            (row["user_id"], row["course_id"], row["semester"]))
        self.db.rollback()
        for user_id, course_id in ((99999, row["course_id"]), (row["user_id"], 99999)):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute("INSERT INTO enrollments (user_id, course_id, semester) VALUES (?, ?, ?)",
                                (user_id, course_id, "2099-1"))
            self.db.rollback()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO courses (code, title, credits) VALUES (?, ?, ?)", ("CS101", "중복", 3))
        self.db.rollback()
        self.db.execute("INSERT INTO enrollments (user_id, course_id, semester) VALUES (?, ?, ?)",
                        (row["user_id"], row["course_id"], "2099-1"))
        self.db.commit()

    def test_delete_cascade_and_course_restrict(self):
        self.seed()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM courses WHERE code = ?", ("CS101",))
        self.db.rollback()
        self.db.execute("DELETE FROM users WHERE id = 1")
        self.db.commit()
        self.assertEqual(self.db.execute("SELECT count(*) FROM enrollments WHERE user_id = 1").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM profiles WHERE user_id = 1").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM enrollments").fetchone()[0], 9)

    def test_old_schema_upgrade_preserves_records(self):
        # Recreate the pre-extension schema in an isolated database.
        self.db.executescript("DROP TABLE enrollments; DROP TABLE courses;")
        before = tuple(self.db.execute("SELECT * FROM users WHERE id = 1").fetchone())
        profile = tuple(self.db.execute("SELECT * FROM profiles WHERE user_id = 1").fetchone())
        module.initialize_database()
        self.assertEqual(before, tuple(self.db.execute("SELECT * FROM users WHERE id = 1").fetchone()))
        self.assertEqual(profile, tuple(self.db.execute("SELECT * FROM profiles WHERE user_id = 1").fetchone()))
        self.assertEqual(self.counts(), (1, 1, 0, 0))

    def test_seed_conflict_rolls_back(self):
        self.db.execute("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                        ("student03@example.test", "unchanged", "admin"))
        self.db.commit()
        with self.assertRaises(ValueError):
            self.seed()
        self.assertEqual(self.counts(), (2, 1, 0, 0))

    def test_cli_backup_and_repeat(self):
        before = self.counts()
        runner = module.app.test_cli_runner()
        result = runner.invoke(args=["seed-demo"], input="cli-test-password\ncli-test-password\n")
        self.assertEqual(result.exit_code, 0, result.output)
        backups = list(module.DATABASE.parent.glob("students.backup-*.sqlite3"))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as backup:
            self.assertEqual(tuple(backup.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                                   for table in ("users", "profiles", "courses", "enrollments")), before)
        result = runner.invoke(args=["seed-demo"], input="another-password\nanother-password\n")
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.counts(), (5, 5, 5, 12))

    def test_existing_login_profile_csrf_logout(self):
        client = module.app.test_client()
        self.assertEqual(client.get("/me").status_code, 302)
        self.assertEqual(client.post("/login").status_code, 400)
        client.get("/login")
        with client.session_transaction() as session:
            token = session["csrf_token"]
        # Verify existing login using a credential confined to the temporary DB.
        response = client.post("/login", data={"email": "student01@example.test",
                               "password": self.password, "csrf_token": token})
        self.assertEqual(response.status_code, 302)
        response = client.get("/me")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"student01@example.test", response.data)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(client.post("/logout").status_code, 400)
        with client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(client.post("/logout", data={"csrf_token": token}).status_code, 302)
        self.assertEqual(client.get("/me").status_code, 302)


if __name__ == "__main__":
    unittest.main()
