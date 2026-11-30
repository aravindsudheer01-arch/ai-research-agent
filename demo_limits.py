"""Atomic, shared SQLite request budget for a single demo deployment."""
import sqlite3
import time
from pathlib import Path


def reserve_request(path='outputs/demo_usage.sqlite3', *, now=None):
    now = time.time() if now is None else now
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path, timeout=5) as db:
        db.execute('CREATE TABLE IF NOT EXISTS requests (created REAL NOT NULL)')
        db.execute('BEGIN IMMEDIATE')
        db.execute('DELETE FROM requests WHERE created <= ?', (now - 86400,))
        daily, minute = db.execute(
            'SELECT COUNT(*), COALESCE(SUM(created > ?), 0) FROM requests', (now - 60,)
        ).fetchone()
        if daily >= 20 or minute >= 1:
            return False
        db.execute('INSERT INTO requests VALUES (?)', (now,))
    return True


def limit_message(path='outputs/demo_usage.sqlite3', *, now=None):
    """Explain the current local limit without consuming another request."""
    import math
    now = time.time() if now is None else now
    with sqlite3.connect(path, timeout=5) as db:
        count, oldest, newest = db.execute(
            'SELECT COUNT(*), MIN(created), MAX(created) FROM requests WHERE created > ?',
            (now - 86400,),
        ).fetchone()
    if count >= 20:
        minutes = max(1, math.ceil((oldest + 86400 - now) / 60))
        return f'The app’s daily demo allowance is used up. Try again in about {minutes} minutes. This is a local app limit, not a Groq quota error.'
    seconds = max(0, math.ceil((newest or 0) + 60 - now))
    if seconds:
        return f'Please wait {seconds} seconds before clicking Research again. This is the app’s one-minute cooldown, not a Groq quota error.'
    return 'The cooldown has finished. You can click Research again.'
