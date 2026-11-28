from contextlib import closing
from datetime import date, timedelta

from src import database
from src.notification_service import get_overdue_loans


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