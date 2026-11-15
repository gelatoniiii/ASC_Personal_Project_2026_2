"""Explicit, repeatable demo inserts; no updates or replacements of existing data."""

import sqlite3

from werkzeug.security import generate_password_hash


def seed_demo_data(db: sqlite3.Connection, password: str) -> None:
    """Insert missing demo records in one transaction; caller prepares the schema."""
    if not password:
        raise ValueError("A non-empty demo password is required.")
    accounts = [
        ("student01@example.test", "student", "김가상", "컴퓨터학부 (가상 데이터)", "010-0000-0001"),
        ("student02@example.test", "student", "이가상", "소프트웨어학부 (가상 데이터)", "010-0000-0002"),
        ("student03@example.test", "student", "박가상", "정보통계학과 (가상 데이터)", "010-0000-0003"),
        ("student04@example.test", "student", "최가상", "컴퓨터학부 (가상 데이터)", "010-0000-0004"),
        ("admin01@example.test", "admin", "관리가상", "학사관리팀 (가상 데이터)", "010-0000-0099"),
    ]
    courses = [
        ("CS101", "프로그래밍 기초", 3),
        ("CS201", "자료구조", 3),
        ("CS202", "데이터베이스", 3),
        ("MATH101", "기초 수학", 3),
        ("LAB101", "컴퓨터 실습", 1),
    ]
    # The same course may be taken again in a different semester.
    records = [
        (1, "CS101", "2025-2", "B+"), (1, "CS101", "2026-1", "A0"),
        (1, "CS202", "2026-2", None), (2, "CS101", "2026-1", "A+"),
        (2, "CS201", "2026-2", None), (2, "LAB101", "2026-2", None),
        (3, "MATH101", "2025-2", "B0"), (3, "CS101", "2026-1", "B+"),
        (3, "CS202", "2026-2", None), (4, "CS101", "2026-1", "A0"),
        (4, "MATH101", "2026-1", "A+"), (4, "CS201", "2026-2", None),
    ]
    with db:
        for email, role, name, department, phone in accounts:
            existing = db.execute("SELECT role FROM users WHERE email = ?", (email,)).fetchone()
            if existing is not None and existing["role"] != role:
                raise ValueError(f"Demo role conflicts with existing account: {email}")
            if existing is None:
                db.execute(
                    "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                    (email, generate_password_hash(password), role),
                )
            user_id = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()["id"]
            db.execute(
                "INSERT INTO profiles (user_id, display_name, department, phone) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id) DO NOTHING", (user_id, name, department, phone),
            )
        db.executemany(
            "INSERT INTO courses (code, title, credits) VALUES (?, ?, ?) "
            "ON CONFLICT(code) DO NOTHING", courses,
        )
        for student, code, semester, grade in records:
            user_id = db.execute(
                "SELECT id FROM users WHERE email = ?", (f"student{student:02}@example.test",)
            ).fetchone()["id"]
            course_id = db.execute("SELECT id FROM courses WHERE code = ?", (code,)).fetchone()["id"]
            db.execute(
                "INSERT INTO enrollments (user_id, course_id, semester, grade) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id, course_id, semester) DO NOTHING",
                (user_id, course_id, semester, grade),
            )
