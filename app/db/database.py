import sqlite3
from pathlib import Path
from app.config import get_settings


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_settings().db_full_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path | None = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS members (
                nim TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                program TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                fine_amount INTEGER NOT NULL DEFAULT 0,
                email TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS books (
                book_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                shelf_code TEXT NOT NULL,
                total_copies INTEGER NOT NULL,
                available_copies INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS loans (
                loan_id TEXT PRIMARY KEY,
                idempotency_key TEXT UNIQUE,
                nim TEXT NOT NULL,
                book_id TEXT NOT NULL,
                loan_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                renewed INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                pdf_filename TEXT,
                FOREIGN KEY (nim) REFERENCES members(nim),
                FOREIGN KEY (book_id) REFERENCES books(book_id)
            );

            CREATE TABLE IF NOT EXISTS rooms (
                room_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                floor TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                facilities TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bookings (
                booking_id TEXT PRIMARY KEY,
                idempotency_key TEXT UNIQUE,
                nim TEXT NOT NULL,
                room_id TEXT NOT NULL,
                booking_date TEXT NOT NULL,
                start_hour INTEGER NOT NULL,
                end_hour INTEGER NOT NULL,
                attendees INTEGER NOT NULL,
                purpose TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'CONFIRMED',
                pdf_filename TEXT,
                FOREIGN KEY (nim) REFERENCES members(nim),
                FOREIGN KEY (room_id) REFERENCES rooms(room_id)
            );

            CREATE TABLE IF NOT EXISTS pending_approvals (
                approval_id TEXT PRIMARY KEY,
                thread_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                nim TEXT NOT NULL,
                summary TEXT NOT NULL,
                reason TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING',
                decision_note TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT,
                actor TEXT NOT NULL,
                event TEXT NOT NULL,
                detail_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS system_faults (
                service_name TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 0,
                error_message TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                msg_id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT NOT NULL,
                nim TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()
