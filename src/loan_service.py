import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import io
import base64
from datetime import datetime, timedelta
from src.database import get_connection


def search_books(query="", category=""):
    """
    Searches books by title/author and optionally filters by category.
    """
    conn = get_connection()
    sql = "SELECT * FROM books WHERE 1=1"
    params = []

    if query:
        sql += " AND (title LIKE ? OR author LIKE ?)"
        params.extend([f"%{query}%", f"%{query}%"])

    if category and category != "All":
        sql += " AND category = ?"
        params.append(category)

    books = conn.execute(sql, params).fetchall()
    conn.close()
    return books


def get_categories():
    """
    Returns distinct categories from the books table.
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT category FROM books WHERE category IS NOT NULL ORDER BY category"
    ).fetchall()
    conn.close()
    return [row["category"] for row in rows]


def get_member_active_loans(member_id):
    """
    Returns all active (unreturned) loans for a given member.
    """
    conn = get_connection()
    sql = """
        SELECT l.id, b.title, b.author, l.loan_date, l.due_date
        FROM loans l
        JOIN books b ON l.book_id = b.id
        WHERE l.member_id = ? AND l.return_date IS NULL
        ORDER BY l.due_date ASC
    """
    loans = conn.execute(sql, (member_id,)).fetchall()
    conn.close()
    return loans


def borrow_book(member_id, book_id):
    """
    Allows a member to borrow a book if they have fewer than 3 active loans
    and the book has available copies (> 0).
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Check active loan count (max 3)
    cursor.execute(
        "SELECT COUNT(*) FROM loans WHERE member_id = ? AND return_date IS NULL",
        (member_id,)
    )
    active_count = cursor.fetchone()[0]
    if active_count >= 3:
        conn.close()
        return False, "You have reached the maximum limit of 3 active loans."

    # Check book availability via available_copies
    cursor.execute("SELECT available_copies FROM books WHERE id = ?", (book_id,))
    book = cursor.fetchone()
    if not book or book["available_copies"] <= 0:
        conn.close()
        return False, "This book is currently not available."

    loan_date = datetime.now().strftime("%Y-%m-%d")
    due_date = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")

    cursor.execute(
        "INSERT INTO loans (member_id, book_id, loan_date, due_date) VALUES (?, ?, ?, ?)",
        (member_id, book_id, loan_date, due_date)
    )
    cursor.execute(
        "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
        (book_id,)
    )

    conn.commit()
    conn.close()
    return True, f"Book borrowed successfully. Due date: {due_date}"


def return_book(loan_id):
    """
    Processes a book return.
    Updates the loan's return_date and increments available_copies by 1.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT book_id, return_date FROM loans WHERE id = ?", (loan_id,))
    loan = cursor.fetchone()

    if not loan:
        conn.close()
        return False, "Loan record not found."

    if loan["return_date"] is not None:
        conn.close()
        return False, "This book has already been returned."

    return_date = datetime.now().strftime("%Y-%m-%d")

    cursor.execute("UPDATE loans SET return_date = ? WHERE id = ?", (return_date, loan_id))
    cursor.execute(
        "UPDATE books SET available_copies = available_copies + 1 WHERE id = ?",
        (loan["book_id"],)
    )

    conn.commit()
    conn.close()
    return True, "Book returned successfully."


def get_dashboard_stats():
    """
    Generates library statistics and base64-encoded charts using pandas and matplotlib.
    """
    conn = get_connection()

    books_df = pd.read_sql_query("SELECT * FROM books", conn)
    loans_df = pd.read_sql_query("SELECT * FROM loans", conn)
    conn.close()

    total_books = len(books_df)
    available_books = (
        int((books_df["available_copies"] > 0).sum())
        if not books_df.empty and "available_copies" in books_df.columns
        else 0
    )
    borrowed_books = total_books - available_books
    total_loans = len(loans_df)

    # Chart 1: Books by Category (Bar Chart)
    category_chart = None
    if not books_df.empty and "category" in books_df.columns:
        plt.figure(figsize=(6, 4))
        category_counts = books_df["category"].value_counts()
        category_counts.plot(kind="bar", color="#0d6efd", edgecolor="black")
        plt.title("Books by Category")
        plt.xlabel("Category")
        plt.ylabel("Number of Books")
        plt.xticks(rotation=30, ha="right")
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png")
        buf.seek(0)
        category_chart = base64.b64encode(buf.getvalue()).decode("utf-8")
        plt.close()

    # Chart 2: Book Availability Status (Pie Chart)
    status_chart = None
    if total_books > 0:
        plt.figure(figsize=(5, 4))
        plt.pie(
            [available_books, borrowed_books],
            labels=["Available", "Borrowed"],
            autopct="%1.1f%%",
            colors=["#198754", "#6c757d"],
            startangle=90
        )
        plt.title("Book Availability Ratio")
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png")
        buf.seek(0)
        status_chart = base64.b64encode(buf.getvalue()).decode("utf-8")
        plt.close()

    return {
        "total_books": total_books,
        "available_books": available_books,
        "borrowed_books": borrowed_books,
        "total_loans": total_loans,
        "category_chart": category_chart,
        "status_chart": status_chart
    }