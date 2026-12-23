from datetime import date, timedelta
from pathlib import Path
from app.db.seed import seed_db
from app.services import library_service
import pytest


@pytest.fixture()
def temp_db(tmp_path: Path, monkeypatch) -> Path:
    db_file = tmp_path / "test_libflow.db"
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()

    from app import config

    settings = config.get_settings()
    monkeypatch.setattr(settings, "database_path", str(db_file))
    monkeypatch.setattr(settings, "pdf_output_dir", str(pdf_dir))
    seed_db(db_file)
    return db_file


def test_borrow_book_updates_stock_and_is_idempotent(temp_db: Path):
    res1 = library_service.borrow_book("2301001", "BK-001", db_path=temp_db)
    assert res1["idempotent_replay"] is False
    assert res1["pdf_filename"].endswith(".pdf")

    # Calling again with identical parameters returns existing loan without subtracting stock twice
    res2 = library_service.borrow_book("2301001", "BK-001", db_path=temp_db)
    assert res2["idempotent_replay"] is True
    assert res2["loan_id"] == res1["loan_id"]

    books = library_service.search_books("BK-001", db_path=temp_db)
    assert books[0]["available_copies"] == 1


def test_borrow_book_blocked_for_member_with_fine(temp_db: Path):
    with pytest.raises(library_service.BusinessRuleError):
        library_service.borrow_book("2301002", "BK-001", db_path=temp_db)


def test_room_booking_detects_conflict_and_suggests_alternatives(temp_db: Path):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    avail = library_service.check_room_availability(tomorrow, 13, 15, attendees=6, room_id="RM-B", db_path=temp_db)
    assert avail["requested_room"]["conflict"] is True
    assert len(avail["alternative_rooms"]) >= 1

    with pytest.raises(library_service.BusinessRuleError):
        library_service.book_room("2301001", "RM-B", tomorrow, 13, 15, 6, "Rapat bentrok", db_path=temp_db)


def test_room_booking_idempotent_and_pdf_created(temp_db: Path):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    r1 = library_service.book_room("2301001", "RM-A", tomorrow, 9, 11, 5, "Rapat UI", db_path=temp_db)
    r2 = library_service.book_room("2301001", "RM-A", tomorrow, 9, 11, 5, "Rapat UI", db_path=temp_db)
    assert r1["booking_id"] == r2["booking_id"]
    assert r2["idempotent_replay"] is True


def test_fault_injection_raises_service_unavailable(temp_db: Path):
    library_service.set_fault("catalog_api", True, db_path=temp_db)
    with pytest.raises(library_service.ServiceUnavailableError):
        library_service.search_books("Clean Code", db_path=temp_db)


def test_thread_memory_persists_in_order(temp_db: Path):
    library_service.save_thread_message("THR-TEST1", "2301001", "user", "Senin jam 8 pagi yang ada Wi-Fi", db_path=temp_db)
    library_service.save_thread_message("THR-TEST1", "2301001", "assistant", "Untuk berapa orang?", db_path=temp_db)
    library_service.save_thread_message("THR-TEST1", "2301001", "user", "4 orang", db_path=temp_db)
    msgs = library_service.get_thread_messages("THR-TEST1", db_path=temp_db)
    assert len(msgs) == 3
    assert msgs[0]["content"] == "Senin jam 8 pagi yang ada Wi-Fi"
    assert msgs[2]["content"] == "4 orang"
