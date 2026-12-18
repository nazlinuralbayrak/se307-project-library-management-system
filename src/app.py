from pathlib import Path
import importlib
from flask import Flask, render_template, redirect, url_for, request, session, flash

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

app = Flask(
    __name__,
    template_folder=str(TEMPLATE_DIR) if TEMPLATE_DIR.exists() else "templates",
    static_folder=str(STATIC_DIR) if STATIC_DIR.exists() else "static",
)
app.secret_key = "dev-secret-key-change-in-production"


def _load_optional_module(module_name: str):
    for candidate in (f"src.{module_name}", module_name):
        try:
            return importlib.import_module(candidate)
        except ModuleNotFoundError:
            continue
    return None


auth_module = _load_optional_module("auth")
loan_service_module = _load_optional_module("loan_service")
notification_module = _load_optional_module("notification_service")
if auth_module and hasattr(auth_module, "auth_bp"):
    app.register_blueprint(auth_module.auth_bp)


def _get_dashboard_context() -> dict:
    context = {
        "stats": {
            "total_books": 0,
            "available_books": 0,
            "active_loans": 0,
            "overdue_loans": 0,
        },
        "notifications": [],
    }
    if loan_service_module and hasattr(loan_service_module, "get_dashboard_stats"):
        try:
            loaded_stats = loan_service_module.get_dashboard_stats()
            if isinstance(loaded_stats, dict):
                context["stats"].update(loaded_stats)
        except KeyError:
            pass


    if notification_module:
        if hasattr(notification_module, "create_overdue_notifications"):
            notification_module.create_overdue_notifications()

        if hasattr(notification_module, "get_notifications"):
            context["notifications"] = notification_module.get_notifications()
        else:
            for fn_name in ("list_notifications", "get_unread_notifications"):
                if hasattr(notification_module, fn_name):
                    context["notifications"] = getattr(notification_module, fn_name)()
                    break

    return context


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    if session.get("role") == "librarian":
        return redirect(url_for("dashboard"))
    return redirect(url_for("books"))

@app.route("/dashboard")
@auth_module.role_required("librarian")
def dashboard():
    return render_template("dashboard.html", **_get_dashboard_context())


if auth_module and not hasattr(auth_module, "login"):
    @app.route("/login")
    def login():
        return render_template("login.html")


if auth_module and not hasattr(auth_module, "register"):
    @app.route("/register")
    def register():
        return render_template("register.html")


if auth_module and notification_module:
    @app.route("/notifications", methods=["GET"])
    @auth_module.role_required("librarian")
    def notifications():
        notification_module.create_overdue_notifications()

        member_id = request.args.get("member_id") or None
        start_date = request.args.get("start_date") or None
        end_date = request.args.get("end_date") or None

        error = None

        try:
            notification_list = notification_module.get_notifications(
                limit=100,
                member_id=member_id,
                start_date=start_date,
                end_date=end_date
            )
        except ValueError as exc:
            notification_list = []
            error = str(exc)

        members = notification_module.get_members()

        return render_template(
            "notifications.html",
            notifications=notification_list,
            members=members,
            selected_member_id=member_id or "",
            start_date=start_date or "",
            end_date=end_date or "",
            error=error
        )

if auth_module and notification_module:
    @app.route("/my-notifications", methods=["GET"])
    @auth_module.role_required("member")
    def my_notifications():
        notification_module.create_overdue_notifications()

        notification_list = notification_module.get_notifications(
            limit=100,
            member_id=session["user_id"]
        )

        return render_template(
            "my_notifications.html",
            notifications=notification_list
        )

if auth_module and loan_service_module:
    @app.route("/books")
    @auth_module.login_required
    def books():
        query = request.args.get("query", "").strip()
        category = request.args.get("category", "")
        book_list = loan_service_module.search_books(query, category)
        active_loans = loan_service_module.get_member_active_loans(session["user_id"])
        return render_template("books.html", books=book_list, active_loans=active_loans)

    @app.route("/borrow/<int:book_id>", methods=["POST"])
    @auth_module.login_required
    def borrow(book_id):
        success, message = loan_service_module.borrow_book(session["user_id"], book_id)
        flash(message, "success" if success else "danger")
        return redirect(url_for("books"))

    @app.route("/return/<int:loan_id>", methods=["POST"])
    @auth_module.login_required
    def return_loan(loan_id):
        own_loans = loan_service_module.get_member_active_loans(session["user_id"])
        if loan_id not in [loan["loan_id"] for loan in own_loans]:
            flash("You can only return your own loans.", "danger")
            return redirect(url_for("books"))
        success, message = loan_service_module.return_book(loan_id)
        flash(message, "success" if success else "danger")
        return redirect(url_for("books"))

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
