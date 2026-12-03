"""Detect overdue loans and manage simulated library notifications."""

from contextlib import closing
from datetime import date

from .database import get_connection


def _find_overdue_loans(conn, today):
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


def get_overdue_loans():
    """Return unreturned loans whose due date has passed."""
    with closing(get_connection()) as conn:
        return _find_overdue_loans(conn, date.today().isoformat())


def create_overdue_notifications():
    """Store one simulated reminder per overdue loan per day."""
    today = date.today().isoformat()
    created_count = 0

    with closing(get_connection()) as conn, conn:
        # Keep the duplicate check and the insert in one write transaction.
        conn.execute("BEGIN IMMEDIATE")

        for loan in _find_overdue_loans(conn, today):
            message = (
                f"Dear {loan['member_name']}, "
                f"your loan for \"{loan['book_title']}\" was due on "
                f"{loan['due_date']}. Please return the book to the library."
            )

            result = conn.execute(
                """
                INSERT INTO notifications (
                    loan_id, member_id, book_id, due_date,
                    message_text, date_created, status
                )
                SELECT ?, ?, ?, ?, ?, ?, 'simulated_sent'
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM notifications
                    WHERE loan_id = ? AND date_created = ?
                )
                """,
                (
                    loan["loan_id"],
                    loan["member_id"],
                    loan["book_id"],
                    loan["due_date"],
                    message,
                    today,
                    loan["loan_id"],
                    today,
                ),
            )
            created_count += result.rowcount

    return created_count