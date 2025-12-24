import sqlite3

DB = "expenses.db"


def connect():
    return sqlite3.connect(DB)


def init_db():
    with connect() as conn:
        conn.execute(
            """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
        """
        )
        conn.execute(
            """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT,
            category TEXT,
            amount REAL
        )
        """
        )
        conn.execute(
            """
        CREATE TABLE IF NOT EXISTS budget (
        user_id INTEGER PRIMARY KEY,
         monthly_limit REAL
        )
        """
        )
