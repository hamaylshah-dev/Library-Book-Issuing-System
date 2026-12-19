LIBRARY BOOK ISSUING SYSTEM
Built with HTML, CSS, Python Flask and SQLite.

FEATURES
- View available books and copy counts
- Search books by title, author or ISBN
- Issue a book to a student
- Return an issued book
- Add new books to the catalogue
- Prevent issuing when no copies are available
- Automatic 14-day due date
- SQLite storage for books and issue records

RUN IN VS CODE (WINDOWS POWERSHELL)
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
py app.py

Open http://127.0.0.1:5000 in your browser.
The library.db database is created automatically. Five sample books are inserted on first run.
This is an educational project, not a production library circulation platform.
