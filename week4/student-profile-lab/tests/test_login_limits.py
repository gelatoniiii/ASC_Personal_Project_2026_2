"""Exercise login limits through the real Flask routes with a temporary DB."""

import logging
import secrets
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from werkzeug.security import generate_password_hash

import app as module
from login_limits import LoginLimits


class LoginLimitTests(unittest.TestCase):
    A = "student-a@example.test"
    B = "student-b@example.test"
    IP = "192.0.2.10"
    OTHER_IP = "192.0.2.11"

    def setUp(self):
        from login_limits import LoginLimits
        module.login_limits = LoginLimits()
        directory = self.enterContext(tempfile.TemporaryDirectory(dir=module.BASE_DIR))
        self.enterContext(patch.object(module, "DATABASE", Path(directory) / "students.sqlite3"))
        self.now = 0
        self.enterContext(patch.object(module, "login_limits", LoginLimits(clock=lambda: self.now)))
        self.good = secrets.token_urlsafe(20)
        self.bad = secrets.token_urlsafe(20)
        self.password_hash = generate_password_hash(self.good)
        with module.app.app_context():
            module.initialize_database()
            db = module.get_db()
            for email in (self.A, self.B):
                user = db.execute(
                    "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                    (email, self.password_hash),
                )
                db.execute("INSERT INTO profiles VALUES (?, ?, ?, ?)",
                           (user.lastrowid, "가상 학생", "가상 학과", "가상 연락처"))
            db.commit()
        self.client = self.new_client()

    def new_client(self):
        client = module.app.test_client()
        self.assertEqual(client.get("/login").status_code, 200)
        return client

    def submit(self, email, password, ip=None, client=None, headers=None):
        client = client or self.client
        with client.session_transaction() as state:
            token = state["csrf_token"]
        return client.post(
            "/login", data={"email": email, "password": password, "csrf_token": token},
            environ_overrides={"REMOTE_ADDR": ip or self.IP}, headers=headers,
        )

    def fail(self, email=None, ip=None, client=None):
        return self.submit(email or self.A, self.bad, ip, client)

    def assert_blocked(self, response, seconds):
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers["Retry-After"], str(seconds))
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_same_sequence_as_baseline_and_protected_page(self):
        self.assertEqual([self.fail().status_code for _ in range(6)], [200] * 5 + [429])
        client = self.new_client()
        with patch.object(module, "check_password_hash") as check:
            self.assert_blocked(self.submit(self.A, self.good, client=client), 600)
        check.assert_not_called()
        with client.session_transaction() as state:
            self.assertNotIn("user_id", state)
        response = client.get("/me")
        self.assertEqual((response.status_code, response.location), (302, "/login"))
        self.now = 600
        response = self.submit(self.A, self.good, client=client)
        self.assertEqual((response.status_code, response.location), (302, "/me"))
        self.assertEqual(client.get("/me").status_code, 200)

    def test_normalized_account_limit_crosses_ip_and_expires_without_extension(self):
        for _ in range(4):
            self.assertEqual(self.fail("  " + self.A.upper() + "  ").status_code, 200)
        self.now = 20
        self.assertEqual(self.fail(ip=self.OTHER_IP).status_code, 200)
        self.now = 619.5
        self.assert_blocked(self.submit(self.A, self.good, self.OTHER_IP), 1)
        self.now = 620
        self.assertEqual(self.submit(self.A, self.good, self.OTHER_IP).status_code, 302)
        self.assertEqual(self.fail(client=self.new_client()).status_code, 200)

    def test_account_failure_window_and_success_reset(self):
        self.assertEqual(self.fail().status_code, 200)
        self.now = 600
        for _ in range(4):
            self.assertEqual(self.fail().status_code, 200)
        other = self.new_client()
        for _ in range(4):
            self.assertEqual(self.fail(self.B, client=other).status_code, 200)
        self.assertEqual(self.submit(self.A, self.good).status_code, 302)
        self.assertEqual(self.fail(self.B, client=other).status_code, 200)
        self.assert_blocked(self.submit(self.B, self.good, client=other), 600)
        client = self.new_client()
        for _ in range(5):
            self.assertEqual(self.fail(client=client).status_code, 200)
        self.assert_blocked(self.fail(client=client), 600)

    def test_ip_combines_accounts_keeps_failures_after_success_and_ignores_forwarding(self):
        for group in range(6):
            for count in range(5):
                if group == 5 and count == 4:
                    self.assertEqual(self.submit(self.B, self.good, client=self.new_client()).status_code, 302)
                self.assertEqual(self.fail(f"unknown-{group}@example.test").status_code, 200)
        self.assert_blocked(self.submit(
            self.B, self.good, headers={"X-Forwarded-For": self.OTHER_IP},
        ), 600)
        self.assertEqual(self.submit(self.B, self.good, self.OTHER_IP, self.new_client()).status_code, 302)
        self.now = 599
        self.assert_blocked(self.submit(self.B, self.good), 1)
        self.now = 600
        self.assertEqual(self.submit(self.B, self.good).status_code, 302)

    def test_both_limits_return_longer_wait(self):
        for _ in range(5):
            self.assertEqual(self.fail().status_code, 200)
        self.now = 20
        for index in range(25):
            self.assertEqual(self.fail(f"unknown-{index}@example.test").status_code, 200)
        self.assert_blocked(self.submit(self.A, self.good), 600)
        self.assert_blocked(self.submit(self.A, self.good, self.OTHER_IP), 580)

    def test_other_account_unaffected_below_ip_limit(self):
        for _ in range(5):
            self.assertEqual(self.fail().status_code, 200)
        self.assert_blocked(self.submit(self.A, self.good), 600)
        self.assertEqual(self.submit(self.B, self.good).status_code, 302)

    def test_missing_account_matches_existing_and_csrf_failures_do_not_count(self):
        missing = "missing@example.test"
        other = self.new_client()
        for _ in range(5):
            response = self.client.post("/login", data={"email": self.A, "password": self.bad})
            self.assertEqual(response.status_code, 400)
        for index in range(6):
            known = self.fail()
            unknown = self.fail(missing, client=other)
            self.assertEqual(known.status_code, 200 if index < 5 else 429)
            self.assertEqual(known.status_code, unknown.status_code)
            self.assertEqual(known.headers.get("Retry-After"), unknown.headers.get("Retry-After"))
            known_body, unknown_body = (response.get_data(as_text=True) for response in (known, unknown))
            with self.client.session_transaction() as source, other.session_transaction() as target:
                self.assertEqual(known_body.replace(source["csrf_token"], ""),
                                 unknown_body.replace(target["csrf_token"], ""))

    def test_logs_contain_only_allowed_fields(self):
        with self.client.session_transaction() as state:
            token = state["csrf_token"]
        cookie = self.client.get_cookie(module.app.config["SESSION_COOKIE_NAME"]).value
        with self.assertLogs(module.login_security_logger, level=logging.INFO) as logs:
            for _ in range(5):
                self.assertEqual(self.fail().status_code, 200)
            self.assert_blocked(self.submit(self.A, self.good), 600)
            self.now = 600
            self.assertEqual(self.submit(self.A, self.good).status_code, 302)
        events = [(record.args[0], record.args[2]) for record in logs.records]
        self.assertEqual(events, [("login_failure", "none")] * 5 + [
            ("login_limit_started", "account"), ("login_blocked", "account"),
            ("login_success", "none"),
        ])
        forbidden = [self.good, self.bad, self.A, self.IP, self.password_hash, cookie,
                     token, module.app.secret_key, module.DUMMY_PASSWORD_HASH]
        for record in logs.records:
            self.assertRegex(record.getMessage(),
                             r"^event=login_\w+ time=\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00 scope=\w+$")
            self.assertFalse(any(value in record.getMessage() for value in forbidden))

    def test_concurrent_requests_cross_boundary_once(self):
        for _ in range(4):
            self.assertEqual(self.fail().status_code, 200)
        barrier = Barrier(2)
        clients = (self.new_client(), self.new_client())

        def submit_at_boundary(client):
            barrier.wait(timeout=5)
            return self.fail(client=client).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(submit_at_boundary, clients))
        self.assertEqual(sorted(statuses), [200, 429])

    def test_head_does_not_consume_login_attempts(self):
        with self.assertNoLogs(module.login_security_logger, level=logging.INFO):
            response = self.client.head("/login", environ_overrides={"REMOTE_ADDR": self.IP})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.limit_rows(), [])

    def test_logging_failure_preserves_authentication_and_limit(self):
        with patch.object(module.login_security_logger, "info", side_effect=OSError):
            for _ in range(5):
                self.assertEqual(self.fail().status_code, 200)
            self.assert_blocked(self.submit(self.A, self.good), 600)
            with self.client.session_transaction() as state:
                self.assertNotIn("user_id", state)
            self.assertEqual(self.client.get("/me").location, "/login")
            self.now = 600
            self.assertEqual(self.submit(self.A, self.good).status_code, 302)
            self.assertEqual(self.client.get("/me").status_code, 200)

    def test_capacity_preserves_live_limits_and_clears_expired_entries(self):
        with patch.object(module, "login_limits", LoginLimits(clock=lambda: self.now, capacity=1)):
            for _ in range(5):
                self.assertEqual(self.fail().status_code, 200)
            self.assert_blocked(self.submit(self.B, self.good), 600)
            self.assert_blocked(self.submit(self.A, self.good), 600)
            self.now = 600
            self.assertEqual(self.submit(self.B, self.good).status_code, 302)
            self.assertEqual(self.limit_rows(), [])
            client = self.new_client()
            self.assertEqual(self.fail(client=client).status_code, 200)
            self.assert_blocked(self.submit(self.A, self.good, self.OTHER_IP, client), 600)
            self.now = 1200
            self.assertEqual(self.submit(self.A, self.good, self.OTHER_IP, client).status_code, 302)


    def test_login_database_error_returns_generic_503_without_session(self):
        with patch.object(module, "check_password_hash", side_effect=sqlite3.OperationalError("private database detail")):
            response = self.submit(self.A, self.good)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private database detail", response.data)
        with self.client.session_transaction() as state:
            self.assertNotIn("user_id", state)
        self.assertEqual(self.limit_rows(), [])

    def limit_rows(self):
        return [(bucket.scope, key, tuple(entry[0]), entry[1], entry[2])
                for bucket in (module.login_limits.accounts, module.login_limits.addresses)
                for key, entry in bucket.entries.items()]
