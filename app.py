from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'library-issuing-demo-key'
DB = Path(__file__).resolve().parent / 'library.db'

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def setup():
    con = db()
    con.execute('CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY AUTOINCREMENT, isbn TEXT UNIQUE NOT NULL, title TEXT NOT NULL, author TEXT NOT NULL, copies INTEGER NOT NULL CHECK(copies >= 0))')
    con.execute('''CREATE TABLE IF NOT EXISTS issues (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL, student_name TEXT NOT NULL, reg_no TEXT NOT NULL, issue_date TEXT NOT NULL, due_date TEXT NOT NULL, returned TEXT, status TEXT NOT NULL DEFAULT 'Issued', FOREIGN KEY(book_id) REFERENCES books(id))''')
    if con.execute('SELECT COUNT(*) FROM books').fetchone()[0] == 0:
        con.executemany('INSERT INTO books(isbn,title,author,copies) VALUES(?,?,?,?)', [
            ('9780131103627','The C Programming Language','Brian W. Kernighan',4),
            ('9780132350884','Clean Code','Robert C. Martin',3),
            ('9780262033848','Introduction to Algorithms','Thomas H. Cormen',2),
            ('9780134685991','Effective Java','Joshua Bloch',3),
            ('9780596007126','Head First Design Patterns','Eric Freeman',2)])
    con.commit(); con.close()

@app.route('/')
def index():
    con = db(); q = request.args.get('search','').strip()
    books = con.execute('''SELECT b.*, b.copies-(SELECT COUNT(*) FROM issues i WHERE i.book_id=b.id AND i.status='Issued') available FROM books b WHERE b.title LIKE ? OR b.author LIKE ? OR b.isbn LIKE ? ORDER BY b.title''', (f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
    titles = con.execute('SELECT COUNT(*) FROM books').fetchone()[0]
    issued = con.execute("SELECT COUNT(*) FROM issues WHERE status='Issued'").fetchone()[0]
    available = con.execute("SELECT COALESCE(SUM(copies-(SELECT COUNT(*) FROM issues i WHERE i.book_id=b.id AND i.status='Issued')),0) FROM books b").fetchone()[0]
    loans = con.execute("SELECT i.*,b.title FROM issues i JOIN books b ON b.id=i.book_id WHERE i.status='Issued' ORDER BY i.id DESC").fetchall()
    con.close()
    return render_template('index.html', books=books, search=q, titles=titles, issued=issued, available=available, loans=loans)

@app.route('/issue', methods=['POST'])
def issue():
    book_id=request.form.get('book_id',type=int); name=request.form.get('student_name','').strip(); reg=request.form.get('reg_no','').strip()
    if not book_id or not name or not reg:
        flash('Please select a book and enter student details.','error'); return redirect(url_for('index'))
    con=db(); book=con.execute('SELECT * FROM books WHERE id=?',(book_id,)).fetchone()
    if book is None: flash('Book not found.','error')
    else:
        count=con.execute("SELECT COUNT(*) FROM issues WHERE book_id=? AND status='Issued'",(book_id,)).fetchone()[0]
        if count >= book['copies']: flash('No copies of this book are currently available.','error')
        else:
            today=datetime.now().date(); due=today+timedelta(days=14)
            con.execute("INSERT INTO issues(book_id,student_name,reg_no,issue_date,due_date,status) VALUES(?,?,?,?,?,'Issued')",(book_id,name,reg,today.strftime('%d %b %Y'),due.strftime('%d %b %Y')))
            con.commit(); flash(f"'{book['title']}' issued successfully. Due date: {due.strftime('%d %b %Y')}.",'success')
    con.close(); return redirect(url_for('index'))

@app.route('/return/<int:issue_id>', methods=['POST'])
def return_book(issue_id):
    con=db(); loan=con.execute('SELECT i.status,b.title FROM issues i JOIN books b ON b.id=i.book_id WHERE i.id=?',(issue_id,)).fetchone()
    if loan is None: flash('Issue record not found.','error')
    elif loan['status'] != 'Issued': flash('This book has already been returned.','error')
    else:
        con.execute("UPDATE issues SET status='Returned', returned=? WHERE id=?",(datetime.now().strftime('%d %b %Y'),issue_id)); con.commit()
        flash(f"'{loan['title']}' returned successfully.",'success')
    con.close(); return redirect(url_for('index'))

@app.route('/add-book', methods=['POST'])
def add_book():
    isbn=request.form.get('isbn','').strip(); title=request.form.get('title','').strip(); author=request.form.get('author','').strip(); copies=request.form.get('copies',type=int)
    if not isbn or not title or not author or copies is None or copies < 1:
        flash('Enter valid book details and at least one copy.','error'); return redirect(url_for('index'))
    con=db()
    try:
        con.execute('INSERT INTO books(isbn,title,author,copies) VALUES(?,?,?,?)',(isbn,title,author,copies)); con.commit(); flash('Book added to catalogue.','success')
    except sqlite3.IntegrityError: flash('This ISBN already exists. ISBN must be unique.','error')
    con.close(); return redirect(url_for('index'))

if __name__ == '__main__':
    setup(); app.run(debug=True)
