"""Local-only student profile practice app using Flask and SQLite."""

from __future__ import annotations

import hmac
import logging
import math
from datetime import datetime, timezone
from hashlib import sha256
from login_limits import LoginLimits
import getpass
import secrets
import sqlite3
import sys
import warnings
from contextlib import closing
from functools import wraps
from pathlib import Path

import click
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "instance" / "students.sqlite3"
ALLOWED_GRADES = ("A+", "A0", "B+", "B0", "C+", "C0", "D+", "D0", "F")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=secrets.token_hex(32),  # A new local session key is created each run.
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,  # Local development uses http://127.0.0.1.
)


login_limits = LoginLimits()
login_security_logger = app.logger.getChild("login_security")
login_security_logger.setLevel(logging.INFO)
DUMMY_PASSWORD_HASH = generate_password_hash(secrets.token_urlsafe(32))


def log_login_event(event: str, scope: str = "none") -> None:
    try:
        login_security_logger.info(
            "event=%s time=%s scope=%s", event,
            datetime.now(timezone.utc).isoformat(timespec="seconds"), scope,
        )
    except Exception:
        # A failing log handler must not change the authentication response.
        return


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        DATABASE.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def initialize_database() -> None:
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            auth_version INTEGER NOT NULL DEFAULT 0 CHECK (auth_version >= 0),
            role TEXT NOT NULL DEFAULT 'student'
                CHECK (role IN ('student', 'admin'))
        );

        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            display_name TEXT NOT NULL,
            department TEXT NOT NULL,
            phone TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY,
            code TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            credits INTEGER NOT NULL CHECK (credits > 0)
        );

        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE RESTRICT,
            semester TEXT NOT NULL,
            grade TEXT,
            UNIQUE (user_id, course_id, semester)
        );
        """
    )

    # Accounts are created only by the explicit seed-demo CLI, never by requests.


@app.cli.command("seed-demo")
@click.option("--password", envvar="DEMO_PASSWORD", prompt="New demo account password",
              hide_input=True, confirmation_prompt=True)
def seed_demo_command(password: str) -> None:
    """Back up the existing database and add synthetic academic records."""
    from datetime import datetime
    from seed_data import seed_demo_data

    if not password:
        raise click.ClickException("A non-empty demo password is required.")
    if DATABASE.exists():
        backup = DATABASE.with_name(
            f"students.backup-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3"
        )
        with closing(sqlite3.connect(backup)) as destination:
            get_db().backup(destination)
        click.echo(f"Backup: {backup}")
    initialize_database()
    try:
        seed_demo_data(get_db(), password)
    except (ValueError, sqlite3.DatabaseError) as error:
        raise click.ClickException(str(error)) from error
    click.echo("Demo data ready. Existing accounts, profiles and grades were preserved.")


@app.cli.command("migrate-auth-version")
def migrate_auth_version_command() -> None:
    """Explicitly back up and add logout revocation state; never run by requests."""
    from datetime import datetime

    db = get_db()
    columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
    if not columns:
        raise click.ClickException("Existing users table required. No changes made.")
    if "auth_version" in columns:
        click.echo("Authentication version already present. No changes made.")
        return
    backup = DATABASE.with_name(
        f"students.backup-auth-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3")
    try:
        with closing(sqlite3.connect(backup)) as destination:
            db.backup(destination)
        with db:
            db.execute("ALTER TABLE users ADD COLUMN auth_version INTEGER NOT NULL "
                       "DEFAULT 0 CHECK (auth_version >= 0)")
    except sqlite3.DatabaseError:
        raise click.ClickException("Authentication migration failed; check the backup.") from None
    click.echo(f"Backup: {backup}")
    click.echo("Authentication version added. Existing data preserved; sign in again.")


def _read_admin_password(prompt: str = "New administrator password (hidden): ") -> str:
    """Never fall back to echoed input, command arguments, or environment values."""
    if not sys.stdin.isatty():
        raise click.ClickException("Run this command directly in an interactive terminal.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass(prompt)
            confirmation = getpass.getpass("Confirm password (hidden): ")
    except (getpass.GetPassWarning, EOFError):
        raise click.ClickException("Hidden terminal input is unavailable. No changes made.") from None
    if not password or not password.strip():
        raise click.ClickException("A non-empty password is required. No changes made.")
    if password != confirmation:
        raise click.ClickException("Passwords do not match. No changes made.")
    return password


def _backup_admin_reset(kind: str = "admin") -> Path:
    """Use a separate reader while the caller holds the write reservation."""
    from datetime import datetime

    backup = DATABASE.with_name(
        f"students.backup-{kind}-password-{datetime.now():%Y%m%d-%H%M%S-%f}"
        f"-{secrets.token_hex(4)}.sqlite3")
    # Refuse to replace any existing backup, even in the unlikely event of a collision.
    with backup.open("xb"):
        pass
    with closing(sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup)) as destination:
            source.backup(destination)
            if destination.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("Backup verification failed")
    return backup


@app.cli.command("reset-admin-password")
def reset_admin_password_command() -> None:
    """Back up and reset only the existing admin01 account; prompt locally."""
    if not DATABASE.is_file():
        raise click.ClickException("Existing database required. No changes made.")
    password = _read_admin_password()
    password_hash = generate_password_hash(password)
    del password
    try:
        # mode=rw prevents accidentally creating another database.
        with closing(sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=rw", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                # No other writer may change the account between backup and commit.
                db.execute("BEGIN IMMEDIATE")
                target = db.execute(
                    "SELECT id, auth_version FROM users WHERE email = ? AND role = ?",
                    ("admin01@example.test", "admin"),
                ).fetchone()
                if target is None:
                    raise click.ClickException("The existing administrator was not found. No changes made.")
                version = target["auth_version"]
                if type(version) is not int or not 0 <= version < 2**63 - 1:
                    raise click.ClickException("Invalid authentication version. No changes made.")
                tables = ("users", "profiles", "courses", "enrollments")
                before = {table: [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY 1")]
                          for table in tables}
                backup = _backup_admin_reset()
                cursor = db.execute(
                    "UPDATE users SET password_hash = ?, auth_version = auth_version + 1 "
                    "WHERE id = ? AND role = ? AND auth_version = ?",
                    (password_hash, target["id"], "admin", version),
                )
                if cursor.rowcount != 1:
                    raise sqlite3.DatabaseError("Account update failed")
                for row in before["users"]:
                    if row["id"] == target["id"]:
                        row["password_hash"] = password_hash
                        row["auth_version"] = version + 1
                after = {table: [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY 1")]
                         for table in tables}
                if before != after:
                    raise sqlite3.DatabaseError("Unexpected data change")
    except (sqlite3.DatabaseError, OSError):
        # Never include DB exceptions, SQL parameters, or credentials in output/logs.
        raise click.ClickException("Backup or password reset failed. Changes were rolled back.") from None
    click.echo(f"Backup: {backup}")
    click.echo("Administrator password reset. All previous sessions for this account are invalid.")


STUDENT_RESET_EMAILS = tuple(f"student{i:02}@example.test" for i in range(1, 5))


def _password_reset_snapshot(db):
    """Compare every table and schema without printing credential material."""
    schema = [tuple(row) for row in db.execute(
        "SELECT type,name,tbl_name,rootpage,sql FROM sqlite_schema ORDER BY type,name")]
    data = {}
    for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name"):
        name = row[0]
        quoted = '"' + name.replace('"', '""') + '"'
        data[name] = [dict(r) for r in db.execute(f"SELECT * FROM {quoted} ORDER BY rowid")]
    return schema, data


@app.cli.command("reset-student-passwords")
def reset_student_passwords_command() -> None:
    """Reset only four fixed example.test practice students via hidden local input."""
    import copy

    if not DATABASE.is_file():
        raise click.ClickException("Existing database required. No changes made.")
    password = _read_admin_password("New shared local practice student password (hidden): ")
    backup = None
    try:
        with closing(sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=rw", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                db.execute("BEGIN IMMEDIATE")
                targets = []
                for email in STUDENT_RESET_EMAILS:
                    rows = db.execute("SELECT id,role,auth_version FROM users WHERE email=?",
                                      (email,)).fetchall()
                    if (len(rows) != 1 or rows[0]["role"] != "student"
                            or type(rows[0]["auth_version"]) is not int
                            or not 0 <= rows[0]["auth_version"] < 2**63 - 1):
                        raise sqlite3.DatabaseError("Invalid target")
                    targets.append(rows[0])
                before = _password_reset_snapshot(db)
                backup = _backup_admin_reset("student")
                click.echo(f"Backup: {backup}")
                with closing(sqlite3.connect(backup)) as saved:
                    saved.row_factory = sqlite3.Row
                    if _password_reset_snapshot(saved) != before:
                        raise sqlite3.DatabaseError("Backup mismatch")
                expected = copy.deepcopy(before)
                for target in targets:
                    hashed = generate_password_hash(password)
                    cursor = db.execute(
                        "UPDATE users SET password_hash=?, auth_version=auth_version+1 "
                        "WHERE id=? AND role=? AND auth_version=?",
                        (hashed, target["id"], "student", target["auth_version"]))
                    if cursor.rowcount != 1:
                        raise sqlite3.DatabaseError("Update failed")
                    for row in expected[1]["users"]:
                        if row["id"] == target["id"]:
                            row["password_hash"] = hashed
                            row["auth_version"] += 1
                if _password_reset_snapshot(db) != expected:
                    raise sqlite3.DatabaseError("Unexpected change")
                for email in STUDENT_RESET_EMAILS:
                    hashed = db.execute("SELECT password_hash FROM users WHERE email=?",
                                        (email,)).fetchone()[0]
                    if not check_password_hash(hashed, password):
                        raise sqlite3.DatabaseError("Hash verification failed")
                if (db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
                        or db.execute("PRAGMA foreign_key_check").fetchall()):
                    raise sqlite3.DatabaseError("Integrity check failed")
            # Verify persisted values through a separate connection after commit.
            with closing(sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro", uri=True)) as saved:
                saved.row_factory = sqlite3.Row
                if _password_reset_snapshot(saved) != expected:
                    raise click.ClickException("Reset committed but reread differed. Check the backup.")
                for email in STUDENT_RESET_EMAILS:
                    hashed = saved.execute("SELECT password_hash FROM users WHERE email=?",
                                           (email,)).fetchone()[0]
                    if not check_password_hash(hashed, password):
                        raise click.ClickException("Reset committed but verification failed. Check the backup.")
    except (sqlite3.DatabaseError, OSError, ValueError):
        raise click.ClickException("Student reset failed; uncommitted changes rolled back. "
                                   "Keep any printed backup path.") from None
    finally:
        del password
    click.echo("Four local practice students reset; password verification passed. "
               "Only their password hashes and auth_version changed; schema and other data preserved. "
               "All previous sessions for these students are invalid.")


@app.before_request
def prepare_request() -> None:
    initialize_database()
    if "auth_version" not in {row["name"] for row in get_db().execute("PRAGMA table_info(users)")}:
        abort(503, description="인증 보안 업데이트가 필요합니다. 관리자가 migrate-auth-version 명령을 실행해야 합니다.")
    # Only identity is stored in the signed session; permissions come from the DB.
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        if type(user_id) is int and 1 <= user_id <= 2**63 - 1:
            g.user = get_db().execute(
                "SELECT id, email, role, auth_version FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        version = session.get("auth_version")
        if (g.user is None or g.user["role"] not in ("student", "admin")
                or type(version) is not int or version != g.user["auth_version"]):
            g.user = None
            session.clear()
    if request.method == "POST":
        submitted = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        # Compare bytes so malformed Unicode tokens are rejected without a TypeError.
        if not expected or not hmac.compare_digest(submitted.encode("utf-8"), expected.encode("utf-8")):
            abort(400, description="요청 토큰이 올바르지 않습니다. 페이지를 새로고침해 주세요.")


def login_required(view):
    """Require a currently existing account before executing a route."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    """Require login and an allowed role read from the database this request."""
    def decorate(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user["role"] not in roles:
                abort(403, description="이 페이지에 접근할 권한이 없습니다.")
            return view(*args, **kwargs)
        return wrapped
    return decorate


@app.teardown_appcontext
def close_db(_error: Exception | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.context_processor
def inject_csrf_token():
    def csrf_token() -> str:
        token = session.get("csrf_token")
        if token is None:
            token = secrets.token_urlsafe(32)
            session["csrf_token"] = token
        return token

    return {"csrf_token": csrf_token}


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    # Include redirects and errors so newly added protected pages are covered too.
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def index():
    if g.user is not None:
        return redirect(url_for("admin_home" if g.user["role"] == "admin" else "profile"))
    return redirect(url_for("login"))


def login_unavailable():
    abort(503, description="로그인을 일시적으로 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        return render_template("login.html", error=None)

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    # Fixed-size, stable digests work across app processes without storing raw identifiers.
    account = sha256(email.encode("utf-8")).digest()
    address = sha256((request.remote_addr or "").encode("utf-8")).digest()
    limits = login_limits

    try:
        db = get_db()
        # Keep the limit check and password result atomic within this process.
        with limits.lock:
            now = limits.clock()
            limits.expire(now)
            account_wait, account_suffix = limits.accounts.restriction(account, now)
            address_wait, address_suffix = limits.addresses.restriction(address, now)
            wait = max(account_wait, address_wait)
            if not wait:
                user = db.execute(
                    "SELECT id, password_hash, role, auth_version FROM users WHERE email = ?", (email,)
                ).fetchone()

                # Unknown accounts do comparable password work and follow the same failure path.
                valid_role = user is not None and user["role"] in ("student", "admin")
                password_hash = user["password_hash"] if valid_role else DUMMY_PASSWORD_HASH
                authenticated = check_password_hash(password_hash, password) and valid_role
                if authenticated:
                    limits.accounts.clear(account)
                else:
                    now = limits.clock()
                    account_started = limits.accounts.record_failure(account, now)
                    address_started = limits.addresses.record_failure(address, now)
    except (sqlite3.DatabaseError, OSError):
        login_unavailable()

    if wait:
        scopes = []
        if account_wait:
            scopes.append("account" + account_suffix)
        if address_wait:
            scopes.append("ip" + address_suffix)
        log_login_event("login_blocked", "+".join(scopes))
        return (
            render_template("login.html", error="로그인 시도가 너무 많습니다. 잠시 후 다시 시도해 주세요."),
            429,
            {"Retry-After": str(math.ceil(wait))},
        )

    if authenticated:
        session.clear()
        session["user_id"] = user["id"]
        session["auth_version"] = user["auth_version"]
        log_login_event("login_success")
        return redirect(url_for("admin_home" if user["role"] == "admin" else "profile"))

    log_login_event("login_failure")
    if account_started:
        log_login_event("login_limit_started", "account")
    if address_started:
        log_login_event("login_limit_started", "ip")
    return render_template("login.html", error="이메일 또는 비밀번호를 확인해 주세요.")


@app.get("/me")
@login_required
def profile():
    # The account identifier comes from the signed-in session, not a URL parameter.
    profile_row = get_db().execute(
        """
        SELECT users.email, profiles.display_name, profiles.department, profiles.phone
        FROM users
        JOIN profiles ON profiles.user_id = users.id
        WHERE users.id = ?
        """,
        (g.user["id"],),
    ).fetchone()
    if profile_row is None:
        session.clear()
        return redirect(url_for("login"))
    return render_template("profile.html", profile=profile_row)


@app.get("/me/academic")
@roles_required("student")
def academic():
    records = get_db().execute(
        """
        SELECT courses.code, courses.title, courses.credits,
               enrollments.semester, enrollments.grade
        FROM enrollments
        JOIN courses ON courses.id = enrollments.course_id
        WHERE enrollments.user_id = ?
        ORDER BY enrollments.semester DESC, courses.code, enrollments.id
        """,
        (g.user["id"],),
    ).fetchall()
    return render_template("academic.html", records=records)


@app.get("/admin")
@roles_required("admin")
def admin_home():
    return render_template("admin.html")


@app.get("/admin/students")
@roles_required("admin")
def admin_students():
    students = get_db().execute(
        """
        SELECT users.id, users.email, profiles.display_name, profiles.department
        FROM users
        LEFT JOIN profiles ON profiles.user_id = users.id
        WHERE users.role = ?
        ORDER BY users.id
        """,
        ("student",),
    ).fetchall()
    return render_template("admin_students.html", students=students)


@app.get("/admin/students/<int:student_id>")
@roles_required("admin")
def admin_student_detail(student_id: int):
    # SQLite INTEGER keys are signed 64-bit values.
    if not 1 <= student_id <= 2**63 - 1:
        abort(404, description="학생을 찾을 수 없습니다.")
    # Validate the target's DB role too; an admin account is not a student record.
    student = get_db().execute(
        """
        SELECT users.id, users.email, profiles.user_id AS profile_user_id,
               profiles.display_name, profiles.department, profiles.phone
        FROM users
        LEFT JOIN profiles ON profiles.user_id = users.id
        WHERE users.id = ? AND users.role = ?
        """,
        (student_id, "student"),
    ).fetchone()
    if student is None:
        abort(404, description="학생을 찾을 수 없습니다.")
    records = get_db().execute(
        """
        SELECT enrollments.id, courses.code, courses.title, courses.credits,
               enrollments.semester, enrollments.grade
        FROM enrollments
        JOIN courses ON courses.id = enrollments.course_id
        WHERE enrollments.user_id = ?
        ORDER BY enrollments.semester DESC, courses.code, enrollments.id
        """,
        (student["id"],),
    ).fetchall()
    return render_template("admin_student_detail.html", student=student, records=records,
                           allowed_grades=ALLOWED_GRADES)


@app.post("/admin/students/<int:student_id>/enrollments/<int:enrollment_id>/grade")
@roles_required("admin")
def admin_update_grade(student_id: int, enrollment_id: int):
    if not (1 <= student_id <= 2**63 - 1 and 1 <= enrollment_id <= 2**63 - 1):
        abort(404, description="대상 학생 또는 수강 내역을 찾을 수 없습니다.")
    submitted = request.form.getlist("grade")
    if len(submitted) != 1 or submitted[0] not in (*ALLOWED_GRADES, ""):
        abort(400, description="허용된 성적 또는 미입력을 선택해 주세요.")
    grade = submitted[0] or None
    db = get_db()
    try:
        with db:
            # Lock before checking the target so it cannot change during this update.
            db.execute("BEGIN IMMEDIATE")
            target = db.execute(
                """
                SELECT enrollments.id
                FROM enrollments
                JOIN users ON users.id = enrollments.user_id
                JOIN courses ON courses.id = enrollments.course_id
                WHERE enrollments.id = ? AND users.id = ? AND users.role = ?
                """,
                (enrollment_id, student_id, "student"),
            ).fetchone()
            if target is None:
                abort(404, description="대상 학생 또는 수강 내역을 찾을 수 없습니다.")
            cursor = db.execute(
                "UPDATE enrollments SET grade = ? WHERE id = ? AND user_id = ?",
                (grade, enrollment_id, student_id),
            )
            saved = db.execute(
                "SELECT grade FROM enrollments WHERE id = ? AND user_id = ?",
                (enrollment_id, student_id),
            ).fetchone()
            if cursor.rowcount != 1 or saved is None or saved["grade"] != grade:
                abort(409, description="성적 저장 결과를 확인할 수 없습니다. 다시 시도해 주세요.")
    except sqlite3.DatabaseError:
        # DB exception text may contain private data; keep logs generic.
        app.logger.error("Grade update failed.")
        abort(503, description="성적을 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.")
    # Only report success after the transaction has committed.
    flash("성적을 저장했습니다.")
    return redirect(url_for("admin_student_detail", student_id=student_id), code=303)


@app.post("/logout")
def logout():
    if g.user is not None:
        try:
            with get_db() as db:
                cursor = db.execute(
                    "UPDATE users SET auth_version = auth_version + 1 "
                    "WHERE id = ? AND auth_version = ? AND auth_version < ?",
                    (g.user["id"], g.user["auth_version"], 2**63 - 1),
                )
                if cursor.rowcount != 1:
                    abort(409, description="로그아웃 상태를 저장할 수 없습니다. 다시 시도해 주세요.")
        except sqlite3.DatabaseError:
            app.logger.error("Logout revocation failed.")
            abort(503, description="로그아웃 상태를 저장하지 못했습니다. 다시 시도해 주세요.")
    # Clear the cookie only after durable revocation has committed.
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    # Keep the development server reachable only from this computer.
    app.run(host="127.0.0.1", port=5000, debug=False)
