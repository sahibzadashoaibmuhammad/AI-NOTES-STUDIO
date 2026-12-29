"""SQLite persistence for accounts and user-owned summary history."""
import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).parent / 'data' / 'app.db'

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory=sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    return con

def init_db():
    with connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        con.execute("CREATE TABLE IF NOT EXISTS summaries (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, filename TEXT NOT NULL, word_count INTEGER NOT NULL, summary_length TEXT NOT NULL, summary TEXT NOT NULL, source_text TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE)")

def create_user(name,email,password_hash):
    try:
        with connect() as con:
            cur=con.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name,email.lower(),password_hash))
            return cur.lastrowid
    except sqlite3.IntegrityError: return None

def get_user(email):
    with connect() as con: return con.execute('SELECT * FROM users WHERE email=?',(email.lower(),)).fetchone()

def save_summary(user_id,filename,word_count,length,summary,source_text=''):
    with connect() as con:
        con.execute('INSERT INTO summaries(user_id,filename,word_count,summary_length,summary,source_text) VALUES(?,?,?,?,?,?)',(user_id,filename,word_count,length,summary,source_text))

def list_summaries(user_id,limit=50):
    with connect() as con: return con.execute('SELECT id,filename,word_count,summary_length,summary,source_text,created_at FROM summaries WHERE user_id=? ORDER BY id DESC LIMIT ?',(user_id,limit)).fetchall()

def delete_summary(user_id,summary_id):
    with connect() as con: con.execute('DELETE FROM summaries WHERE id=? AND user_id=?',(summary_id,user_id))
