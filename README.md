# Library Management System

**Course:** SE307 Programming with Python · Fall 2026–27
**Topic code:** SE307-13   ·   **Working as:** Group (4 members)
**Agreed extra feature(s):** Simulated e-mail notifications for overdue books

## Members

| Name | Student no. | GitHub username |
|---|---|---|
| Nazlınur Albayrak | 230201006 | @nazlinuralbayrak |
| Mehmet Ali Kanevetci | 230201041 | @MehmetAlikkk |
| Emir Sirmen Ersoy | 230201025 | @Sirmen3410 |
| Yaman Balcı | 220201081 | @yamanbalci |

## What the project does

A web-based library management system for librarians and registered members. Books, members, loans and notifications are stored in an SQLite database and handled by an object-oriented Python backend with a Flask web interface. Members can search the catalogue and borrow or return books under due-date rules; librarians manage the catalogue, see overdue loans and a statistics dashboard, and the system produces simulated e-mail warnings for overdue books.

## How to install and run

```bash
git clone https://github.com/nazlinuralbayrak/se307-project-library-management-system.git
cd se307-project-library-management-system
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
flask --app src.app run
```
### Demo accounts (synthetic test data)

The following test accounts are automatically created by `seed_data()` in `src/database.py` when the database is initialized:

| Role | E-mail | Password |
|---|---|---|
| Librarian | `admin@library.com` | `admin123` |
| Member | `student@library.com` | `student123` |

> These are synthetic accounts for testing purposes only. Any additional accounts created via the registration page are stored only in your local `data/library.db` file.

### Recreating the Database
Whenever the database schema or seed data changes, delete the existing `data/library.db` file and run the following command with the virtual environment activated:

```bash
python src/database.py
```

### Running tests

```bash
pytest
```

## Data

| Data / file | Source (link) or "created by us" | Licence / terms of use |
|---|---|---|
| `data/library.db` | Created by us (synthetic data) | Free to use |
| `data/sample_books.csv` | Created by us (synthetic book catalogue) | Free to use |

> No real people's personal data, passwords or health records are stored.

## Folder structure

```
├── README.md
├── requirements.txt
├── src/                 # app.py (Flask entry point and role-based routing), database, OOP models, auth, loans, notifications
├── templates/ static/   # HTML templates and styling
├── tests/               # pytest unit tests
├── data/                # SQLite database and sample CSV data
├── notebooks/           # project.ipynb
└── video.md             # link to the presentation video
```

## Who did what

| Member | Main responsibilities | Main files / branches |
|---|---|---|
| @nazlinuralbayrak | Database schema, models (OOP), synthetic data population, Flask app skeleton and dashboard/notifications wiring | `src/models.py`, `src/database.py`, `data/sample_books.csv`, `src/app.py`, `notebooks` (`feature-database-models`, `feature-app`) |
| @MehmetAlikkk | Authentication, user roles (librarian/member), session and role-based access, catalogue/borrow/return routes and role-based redirects in `src/app.py`, shared navbar with logout, auth tests | `src/auth.py`, `templates/login.html`, `templates/register.html`, `templates/_navbar.html` (`feature-auth`, `feature-navbar`) |
| @yamanbalci | Book catalogue search, loan & return logic, statistics dashboard | `src/loan_service.py`, `templates/books.html`, `templates/dashboard.html` (`feature-loans`) |
| @Sirmen3410 | Overdue check logic, simulated e-mail notifications, log filtering | `src/notification_service.py`, `templates/notifications.html`, `tests` (`feature-notifications`) |

Every member commits their own work from their own GitHub account.

## External code, libraries and AI tools

| What | Used for | Where |
|---|---|---|
| Flask | Web interface and routing | `src/app.py`, `templates/` |
| SQLite3 | Relational database storage | `src/database.py` |
| pandas, Matplotlib | Statistics and dashboard charts | `src/loan_service.py`, `templates/dashboard.html` |
| pytest | Unit testing core rules | `tests/` |
| AI assistant (Gemini and Claude) | Project guidance, architectural setup, Git troubleshooting, drafting | Project structure, notebook drafting |

## Reports and video

- Note: This README serves as the final project report.
- Presentation video: link added at the final
