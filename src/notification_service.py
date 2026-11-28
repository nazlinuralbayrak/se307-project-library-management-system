"""Detect overdue loans and manage simulated library notifications."""

from contextlib import closing
from datetime import date

from .database import get_connection


def get_overdue_loans():
    """Return unreturned loans whose due date has passed."""
    today = date.today().isoformat()

    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT
                loans.id AS loan_id,
                loans.member_id,
                members.name AS member_name,
                loans.book_id,
                books.title AS book_title,
                loans.due_date
            FROM loans
            JOIN members ON members.id = loans.member_id
            JOIN books ON books.id = loans.book_id
            WHERE loans.return_date IS NULL
              AND loans.due_date < ?
            ORDER BY loans.due_date, loans.id
            """,
            (today,),
        ).fetchall()