from datetime import date, timedelta
from pathlib import Path
from app.db.database import get_connection, init_db


def seed_db(db_path: Path | None = None) -> None:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        existing_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        if existing_books > 0:
            return

        members = [
            ("2301001", "Raka Pratama", "Teknik Informatika", 1, 0, "raka.pratama@uhn.ac.id"),
            ("2301002", "Nadia Kusuma", "Sistem Informasi", 1, 12000, "nadia.kusuma@uhn.ac.id"),
            ("2301003", "Bima Saputra", "Sains Data", 1, 0, "bima.saputra@uhn.ac.id"),
        ]
        conn.executemany(
            "INSERT INTO members (nim, name, program, active, fine_amount, email) VALUES (?, ?, ?, ?, ?, ?)",
            members,
        )

        books = [
            ("BK-001", "Clean Code: A Handbook of Agile Software Craftsmanship", "Robert C. Martin", "Software Engineering", "RAK-A1", 3, 2),
            ("BK-002", "Designing Data-Intensive Applications", "Martin Kleppmann", "Sistem & Data", "RAK-A2", 2, 1),
            ("BK-003", "Hands-On Machine Learning with Scikit-Learn", "Aurélien Géron", "AI & ML", "RAK-B1", 2, 0),
            ("BK-004", "Deep Learning", "Ian Goodfellow", "AI & ML", "RAK-B1", 2, 2),
            ("BK-005", "AI Engineering: Building Applications with Foundation Models", "Chip Huyen", "AI & ML", "RAK-B2", 3, 3),
            ("BK-006", "The Pragmatic Programmer", "David Thomas & Andrew Hunt", "Software Engineering", "RAK-A1", 2, 1),
            ("BK-007", "Database System Concepts", "Abraham Silberschatz", "Sistem & Data", "RAK-A3", 3, 2),
            ("BK-008", "Introduction to Algorithms (CLRS)", "Thomas H. Cormen", "Algoritma", "RAK-C1", 2, 1),
            ("BK-009", "Building Microservices", "Sam Newman", "Software Engineering", "RAK-A2", 2, 2),
            ("BK-010", "Fundamentals of Data Engineering", "Joe Reis & Matt Housley", "Sistem & Data", "RAK-A3", 2, 2),
        ]
        conn.executemany(
            "INSERT INTO books (book_id, title, author, category, shelf_code, total_copies, available_copies) VALUES (?, ?, ?, ?, ?, ?, ?)",
            books,
        )

        rooms = [
            ("RM-A", "Ruang Rapat Harkat A", "Lantai 2", 6, "TV 55\", Whiteboard, AC, Wi-Fi"),
            ("RM-B", "Ruang Diskusi Harkat B", "Lantai 2", 8, "Proyektor, Whiteboard, AC, Colokan"),
            ("RM-C", "Ruang Kolaborasi C", "Lantai 3", 12, "Smartboard, Video Conference, AC"),
            ("RM-D", "Ruang Fokus D", "Lantai 3", 4, "Monitor 27\", Whiteboard, AC"),
        ]
        conn.executemany(
            "INSERT INTO rooms (room_id, name, floor, capacity, facilities) VALUES (?, ?, ?, ?, ?)",
            rooms,
        )

        today = date.today()
        tomorrow = today + timedelta(days=1)

        # Seed 1 active loan and 1 existing booking so conflict demo works immediately
        conn.execute(
            """
            INSERT INTO loans (loan_id, idempotency_key, nim, book_id, loan_date, due_date, renewed, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "LN-SEED01",
                "seed-loan-01",
                "2301002",
                "BK-003",
                (today - timedelta(days=13)).isoformat(),
                (today - timedelta(days=6)).isoformat(),
                0,
                "ACTIVE",
            ),
        )

        conn.execute(
            """
            INSERT INTO bookings (booking_id, idempotency_key, nim, room_id, booking_date, start_hour, end_hour, attendees, purpose, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "BG-SEED01",
                "seed-booking-01",
                "2301003",
                "RM-B",
                tomorrow.isoformat(),
                13,
                15,
                6,
                "Diskusi Kelompok Capstone Sains Data",
                "CONFIRMED",
            ),
        )

        faults = [
            ("catalog_api", 0, "503 Service Unavailable: Server Katalog Buku sedang sibuk."),
            ("booking_api", 0, "504 Gateway Timeout: Sistem Reservasi Ruang tidak merespons."),
        ]
        conn.executemany(
            "INSERT INTO system_faults (service_name, enabled, error_message) VALUES (?, ?, ?)",
            faults,
        )

        conn.commit()
    finally:
        conn.close()
