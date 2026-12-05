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



def get_notifications(limit=20, member_id=None, start_date=None, end_date=None):
    """Return notification history with optional member and date filters."""
    filters = []
    params = []

    if member_id is not None and member_id != "":
        try:
            member_id = int(member_id)
        except (TypeError, ValueError):
            raise ValueError("Member ID must be a valid integer.")

        if member_id <= 0:
            raise ValueError("Member ID must be positive.")

        filters.append("notifications.member_id = ?")
        params.append(member_id)

    for field, value, operator in (
        ("start_date", start_date, ">="),
        ("end_date", end_date, "<="),
    ):
        if value:
            try:
                value = date.fromisoformat(value).isoformat()
            except (TypeError, ValueError):
                raise ValueError(f"Invalid {field} format.")

            filters.append(f"notifications.date_created {operator} ?")
            params.append(value)

    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date cannot be after end date.")

    query = """
        SELECT
            notifications.id,
            notifications.loan_id,
            notifications.member_id,
            members.name AS member_name,
            notifications.book_id,
            books.title AS book_title,
            notifications.due_date,
            notifications.message_text,
            notifications.date_created,
            notifications.status
        FROM notifications
        JOIN members ON members.id = notifications.member_id
        JOIN books ON books.id = notifications.book_id
    """

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += """
        ORDER BY notifications.date_created DESC, notifications.id DESC
        LIMIT ?
    """

    params.append(max(1, int(limit)))

    with closing(get_connection()) as conn:
        return conn.execute(query, params).fetchall()


def get_members():
    """Return members for the notification filter dropdown."""
    with closing(get_connection()) as conn:
        return conn.execute(
            """
            SELECT id, name
            FROM members
            ORDER BY name COLLATE NOCASE
            """
        ).fetchall()
