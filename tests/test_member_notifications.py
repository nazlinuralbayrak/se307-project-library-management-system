
from datetime import date, timedelta

import pytest

from src import database
from src.app import app


@pytest.fixture
def configured_app(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()

    future_date = (date.today() + timedelta(days=30)).isoformat()
    loan_date = date.today().isoformat()

    with database.get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO members (id, name, email, password_hash, role)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (1, "Member One", "one@test.com", "hash", "member"),
                (2, "Member Two", "two@test.com", "hash", "member"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO books (id, title, author, isbn)
            VALUES (?, ?, ?, ?)
            """,
            [
                (1, "Book One", "Author One", "TEST-001"),
                (2, "Book Two", "Author Two", "TEST-002"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO loans (id, member_id, book_id, loan_date, due_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (1, 1, 1, loan_date, future_date),
                (2, 2, 2, loan_date, future_date),
            ],
        )

        conn.executemany(
            """
            INSERT INTO notifications (
                loan_id, member_id, book_id, due_date,
                message_text, date_created, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (1, 1, 1, future_date, "Private reminder for Member One",
                 loan_date, "simulated_sent"),
                (2, 2, 2, future_date, "Private reminder for Member Two",
                 loan_date, "simulated_sent"),
            ],
        )

        conn.commit()

    app.config["TESTING"] = True
    return app


def test_member_can_only_see_own_notifications(configured_app):
    client = configured_app.test_client()

    with client.session_transaction() as session:
        session.update(
            user_id=1,
            role="member",
            name="Member One",
        )

    response = client.get("/my-notifications?member_id=2")

    assert response.status_code == 200
    assert b"Private reminder for Member One" in response.data
    assert b"Private reminder for Member Two" not in response.data


def test_anonymous_user_cannot_access_member_notifications(configured_app):
    client = configured_app.test_client()

    response = client.get("/my-notifications")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_librarian_cannot_access_member_notification_page(configured_app):
    client = configured_app.test_client()

    with client.session_transaction() as session:
        session.update(
            user_id=1,
            role="librarian",
            name="Library Admin",
        )

    response = client.get("/my-notifications")

    assert response.status_code == 403
