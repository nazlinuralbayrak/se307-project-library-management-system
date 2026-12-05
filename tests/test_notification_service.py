import pytest

from contextlib import closing
from datetime import date, timedelta

from src import database
from src.notification_service import get_overdue_loans, get_notifications
def test_only_overdue_unreturned_loans_are_listed(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()

    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    loan_date = (today - timedelta(days=7)).isoformat()
    today = today.isoformat()

    with closing(database.get_connection()) as conn:
        conn.execute("""
            INSERT INTO members (id, name, email, password_hash)
            VALUES (1, 'Test Member', 'member@example.com', 'test-hash')
        """)
        conn.executemany(
            "INSERT INTO books (id, title, author, isbn) VALUES (?, ?, ?, ?)",
            [
                (1, "Overdue Book", "Test Author", "TEST-001"),
                (2, "Due Today", "Test Author", "TEST-002"),
                (3, "Returned Book", "Test Author", "TEST-003"),
            ],
        )
        conn.executemany(
            """
            INSERT INTO loans
                (member_id, book_id, loan_date, due_date, return_date, status)
            VALUES (1, ?, ?, ?, ?, ?)
            """,
            [
                (1, loan_date, yesterday, None, "active"),
                (2, loan_date, today, None, "active"),
                (3, loan_date, yesterday, yesterday, "returned"),
            ],
        )
        conn.commit()

    results = get_overdue_loans()
    assert [row["book_title"] for row in results] == ["Overdue Book"]


def test_notifications_can_be_filtered_by_member_and_date(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()

    with closing(database.get_connection()) as conn:
        conn.executemany(
            """
            INSERT INTO members (id, name, email, password_hash)
            VALUES (?, ?, ?, ?)
            """,
            [
                (1, "Member One", "one@example.com", "hash"),
                (2, "Member Two", "two@example.com", "hash"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO books (id, title, author, isbn)
            VALUES (?, ?, ?, ?)
            """,
            [
                (1, "Book One", "Author One", "ISBN-001"),
                (2, "Book Two", "Author Two", "ISBN-002"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO loans (id, member_id, book_id, loan_date, due_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (1, 1, 1, "2026-11-01", "2026-11-15"),
                (2, 2, 2, "2026-11-02", "2026-11-16"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO notifications (
                id, loan_id, member_id, book_id,
                due_date, message_text, date_created, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (1, 1, 1, 1, "2026-11-15", "First reminder",
                 "2026-12-01", "simulated_sent"),
                (2, 1, 1, 1, "2026-11-15", "Second reminder",
                 "2026-12-03", "simulated_sent"),
                (3, 2, 2, 2, "2026-11-16", "Other member reminder",
                 "2026-12-02", "simulated_sent"),
            ],
        )

        conn.commit()

    all_rows = get_notifications()
    assert len(all_rows) == 3

    member_rows = get_notifications(member_id=1)
    assert len(member_rows) == 2

    date_rows = get_notifications(
        start_date="2026-12-02",
        end_date="2026-12-03",
    )
    assert len(date_rows) == 2

    combined_rows = get_notifications(
        member_id=1,
        start_date="2026-12-02",
        end_date="2026-12-03",
    )
    assert len(combined_rows) == 1
    assert combined_rows[0]["message_text"] == "Second reminder"


def test_notification_filters_reject_invalid_values():
    with pytest.raises(ValueError, match="Member ID must be a valid integer"):
        get_notifications(member_id="abc")

    with pytest.raises(ValueError, match="Member ID must be positive"):
        get_notifications(member_id=0)

    with pytest.raises(ValueError, match="Invalid start_date format"):
        get_notifications(start_date="12/01/2026")

    with pytest.raises(ValueError, match="Start date cannot be after end date"):
        get_notifications(
            start_date="2026-12-04",
            end_date="2026-12-01"
        )
