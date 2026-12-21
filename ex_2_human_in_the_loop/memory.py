# Memory: what the agent knows from before.
#
#   short term -> the `messages` list in agent.py. One post, then it is gone.
#   long term  -> modguard.db, a small SQLite database (this file).
#                 It keeps every user (strikes, status, moderator notes) and
#                 every post with the decision taken on it.
#
# Because decisions are saved, the agent can look at a user's history and
# at how the moderator handled similar posts earlier.

import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_FILE = Path(__file__).parent / "modguard.db"


def connect():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row  # rows behave like dicts
    return connection


def setup():
    """Create the two tables the first time the program runs."""
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            username        TEXT PRIMARY KEY,
            strikes         INTEGER DEFAULT 0,
            status          TEXT DEFAULT 'active',   -- active / suspended / banned
            suspended_until TEXT DEFAULT '',
            notes           TEXT DEFAULT ''          -- what moderators said about this user
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS posts (
            post_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT,
            text       TEXT,
            decision   TEXT DEFAULT 'pending',       -- pending / allowed / removed
            rule_id    TEXT DEFAULT '',
            confidence INTEGER DEFAULT 0,
            reason     TEXT DEFAULT '',
            decided_by TEXT DEFAULT '',              -- agent / moderator
            created_on TEXT
        )""")


# ---------------------------------------------------------------
# users: create, read, update
# ---------------------------------------------------------------

def get_user(username):
    """Read a user. A name we have never seen is created as a new user."""
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO users (username) VALUES (?)", (username,))
        return dict(db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone())


def add_strike(username):
    get_user(username)  # makes sure the user exists before we count
    with connect() as db:
        db.execute("UPDATE users SET strikes = strikes + 1 WHERE username = ?", (username,))
    return get_user(username)["strikes"]


def set_status(username, status, days=0):
    """status is active, suspended or banned. days is only for suspended."""
    until = str(date.today() + timedelta(days=days)) if status == "suspended" else ""
    with connect() as db:
        db.execute("UPDATE users SET status = ?, suspended_until = ? WHERE username = ?",
                   (status, until, username))


def add_note(username, note):
    """Keep a dated line about this user, written when a moderator decides something."""
    line = str(date.today()) + ": " + note + "\n"
    with connect() as db:
        db.execute("UPDATE users SET notes = notes || ? WHERE username = ?", (line, username))


# ---------------------------------------------------------------
# posts: create, read, update
# ---------------------------------------------------------------

def save_post(username, text):
    """Store a new post as 'pending' and return its id."""
    with connect() as db:
        cursor = db.execute("INSERT INTO posts (username, text, created_on) VALUES (?, ?, ?)",
                            (username, text, str(date.today())))
        return cursor.lastrowid


def get_post(post_id):
    with connect() as db:
        row = db.execute("SELECT * FROM posts WHERE post_id = ?", (post_id,)).fetchone()
        return dict(row) if row else None


def decide_post(post_id, decision, rule_id, confidence, reason, decided_by):
    with connect() as db:
        db.execute("""UPDATE posts SET decision = ?, rule_id = ?, confidence = ?,
                      reason = ?, decided_by = ? WHERE post_id = ?""",
                   (decision, rule_id, confidence, reason, decided_by, post_id))


def decided_posts():
    """Every post that already has a decision. retrieval.py searches these."""
    with connect() as db:
        rows = db.execute("SELECT * FROM posts WHERE decision != 'pending'").fetchall()
        return [dict(row) for row in rows]


def user_history(username):
    """A short text summary of a user, for the agent to read."""
    user = get_user(username)
    with connect() as db:
        rows = db.execute("""SELECT text, decision, rule_id FROM posts
                             WHERE username = ? AND decision != 'pending'
                             ORDER BY post_id DESC LIMIT 5""", (username,)).fetchall()
    lines = [f"@{username}: status {user['status']}, strikes {user['strikes']}"]
    if user["notes"]:
        lines.append("Moderator notes:\n" + user["notes"].strip())
    if rows:
        lines.append("Last posts:")
        for row in rows:
            lines.append(f"- [{row['decision']} {row['rule_id']}] {row['text']}")
    else:
        lines.append("No earlier posts.")
    return "\n".join(lines)
