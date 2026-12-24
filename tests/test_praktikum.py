"""Comprehensive automated tests for Praktikum 1, 2, and 3 (LibFlow AI)."""
from datetime import date, timedelta
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
import pytest

from app import config
from app.agent import graph
from app.agent.guardrails import evaluate_booking_guardrail
from app.agent.retriever import PolicyRetriever
from app.db.seed import seed_db
from app.main import app
from app.mcp_server import server as mcp_server
from app.observability.tracer import ExecutionTracer
from app.services import library_service


@pytest.fixture()
def temp_env(tmp_path: Path, monkeypatch) -> Path:
    db_file = tmp_path / "test_praktikum.db"
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()

    settings = config.get_settings()
    monkeypatch.setattr(settings, "database_path", str(db_file))
    monkeypatch.setattr(settings, "pdf_output_dir", str(pdf_dir))
    monkeypatch.setattr(settings, "max_room_duration_hours", 2.0)
    monkeypatch.setattr(settings, "max_booking_days_ahead", 7)
    monkeypatch.setattr(settings, "max_fine_auto_allow", 0)
    monkeypatch.setattr(settings, "max_agent_steps", 8)
    seed_db(db_file)
    return db_file


def _make_state(thread_id: str = "THR-TEST", nim: str = "2301001") -> dict:
    return {
        "thread_id": thread_id,
        "nim": nim,
        "user_message": "",
        "policy_context": "",
        "messages": [],
        "iterations": 0,
        "max_steps": 8,
        "final_answer": "",
        "pending_approval": None,
        "pdf_urls": [],
        "status": "completed",
    }


def _mock_llm_response(content: str = "", tool_calls: list | None = None, pt: int = 100, ct: int = 20):
    msg = SimpleNamespace(content=content, tool_calls=tool_calls or [])
    usage = SimpleNamespace(prompt_tokens=pt, completion_tokens=ct)
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=usage)


# ---------------------------------------------------------------------------
# PRAKTIKUM 1: Retriever (BM25), Multi-turn Memory, Bounded Autonomy, API
# ---------------------------------------------------------------------------

def test_policy_retriever_bm25_matches_relevant_docs():
    retriever = PolicyRetriever()
    buku_docs = retriever.search("denda keterlambatan buku", top_k=2)
    assert len(buku_docs) >= 1
    assert any(d["source"] == "aturan_buku.md" for d in buku_docs)

    ruang_docs = retriever.search("kapasitas durasi booking ruang rapat", top_k=2)
    assert len(ruang_docs) >= 1
    assert any(d["source"] == "aturan_ruang.md" for d in ruang_docs)


def test_run_library_agent_uses_multi_turn_memory(temp_env: Path, monkeypatch):
    tid = "THR-MULTI-1"
    library_service.save_thread_message(tid, "2301001", "user", "Cari ruang besok pagi yang ada proyektornya.")
    library_service.save_thread_message(tid, "2301001", "assistant", "Untuk berapa orang?")

    captured_messages = []

    def fake_create(**kwargs):
        captured_messages.append(kwargs["messages"])
        return _mock_llm_response(content="RM-B tersedia jam 09.00-11.00 untuk 6 orang.")

    fake_client = MagicMock()
    fake_client.chat.completions.create.side_effect = fake_create
    monkeypatch.setattr(graph, "get_llm_client", lambda: fake_client)
    monkeypatch.setattr(graph, "get_model_name", lambda: "fake-model")

    res = graph.run_library_agent(tid, "2301001", "Kami berenam, jam 9 sampai 11.")
    assert res["status"] == "completed"
    sent = captured_messages[0]
    contents = [m["content"] for m in sent]
    assert any("proyektornya" in c for c in contents)
    assert any("Untuk berapa orang?" in c for c in contents)
    assert any("Kami berenam" in c for c in contents)

    # New turn must also be persisted in chat_messages
    history = library_service.get_thread_messages(tid)
    assert len(history) == 4


def test_run_library_agent_respects_max_agent_steps(temp_env: Path, monkeypatch):
    settings = config.get_settings()
    monkeypatch.setattr(settings, "max_agent_steps", 2)

    always_tool = SimpleNamespace(
        id="call_loop",
        function=SimpleNamespace(name="get_member_status", arguments='{"nim":"2301001"}'),
    )
    fake_client = MagicMock()
    fake_client.chat.completions.create.return_value = _mock_llm_response(tool_calls=[always_tool])
    monkeypatch.setattr(graph, "get_llm_client", lambda: fake_client)
    monkeypatch.setattr(graph, "get_model_name", lambda: "fake-model")

    res = graph.run_library_agent("THR-LOOP", "2301001", "Cek status terus menerus")
    assert fake_client.chat.completions.create.call_count == 2
    assert res["trace"]["tool_calls"] == 1


def test_fastapi_meta_and_state_endpoints(temp_env: Path):
    client = TestClient(app)
    r_index = client.get("/")
    assert r_index.status_code == 200
    assert "LibFlow" in r_index.text

    r_meta = client.get("/api/meta")
    assert r_meta.status_code == 200
    meta = r_meta.json()
    assert meta["max_steps"] == 8
    assert meta["max_room_duration_hours"] == 2.0

    r_state = client.get("/api/state")
    assert r_state.status_code == 200
    state = r_state.json()
    assert len(state["books"]) == 10
    assert len(state["rooms"]) == 4
    assert len(state["members"]) == 3


# ---------------------------------------------------------------------------
# PRAKTIKUM 2: Error handling (2.0), Schemas, list_my_loans (2.1), get_room_detail (2.3), MCP
# ---------------------------------------------------------------------------

def test_latihan_2_0_llm_error_handled_gracefully(temp_env: Path, monkeypatch):
    fake_client = MagicMock()
    fake_client.chat.completions.create.side_effect = RuntimeError("Model 'model-ngawur' tidak ditemukan")
    monkeypatch.setattr(graph, "get_llm_client", lambda: fake_client)
    monkeypatch.setattr(graph, "get_model_name", lambda: "model-ngawur")

    res = graph.run_library_agent("THR-ERR", "2301001", "Halo")
    assert res["status"] == "error"
    assert "model-ngawur" in res["answer"]
    assert res["trace"]["steps"][-1]["status"] == "error"


def test_tool_definitions_include_list_my_loans_and_get_room_detail():
    names = [t["function"]["name"] for t in graph.TOOL_DEFINITIONS]
    assert len(names) == 9
    assert "list_my_loans" in names
    assert "get_room_detail" in names
    for tool in graph.TOOL_DEFINITIONS:
        fn = tool["function"]
        assert fn["description"].strip() != ""
        assert "properties" in fn["parameters"]


def test_dispatch_list_my_loans_filters_active_only(temp_env: Path):
    # Borrow one book for Raka and mark another returned to ensure filtering works
    borrowed = library_service.borrow_book("2301001", "BK-001")
    borrowed2 = library_service.borrow_book("2301001", "BK-002")
    conn = library_service.get_connection()
    conn.execute("UPDATE loans SET status = 'RETURNED' WHERE loan_id = ?", (borrowed2["loan_id"],))
    conn.commit()
    conn.close()

    tracer = ExecutionTracer("THR-LOANS")
    res_nadia, _, _ = graph._dispatch_tool("list_my_loans", json.dumps({"nim": "2301002"}), _make_state(nim="2301002"), tracer)
    assert len(res_nadia["loans"]) == 1
    assert res_nadia["loans"][0]["loan_id"] == "LN-SEED01"
    assert res_nadia["loans"][0]["status"] == "ACTIVE"

    res_raka, _, _ = graph._dispatch_tool("list_my_loans", json.dumps({"nim": "2301001"}), _make_state(), tracer)
    assert [l["loan_id"] for l in res_raka["loans"]] == [borrowed["loan_id"]]


def test_dispatch_get_room_detail_found_and_missing(temp_env: Path):
    tracer = ExecutionTracer("THR-ROOM")
    res, _, _ = graph._dispatch_tool("get_room_detail", json.dumps({"room_id": "rm-c"}), _make_state(), tracer)
    assert res["room_id"] == "RM-C"
    assert res["name"] == "Ruang Kolaborasi C"
    assert res["floor"] == "Lantai 3"
    assert res["capacity"] == 12
    assert "Smartboard" in res["facilities"]

    missing, _, _ = graph._dispatch_tool("get_room_detail", json.dumps({"room_id": "RM-Z"}), _make_state(), tracer)
    assert "error" in missing
    assert "tidak ditemukan" in missing["error"]


def test_dispatch_pydantic_validation_and_unknown_tool(temp_env: Path):
    tracer = ExecutionTracer("THR-VAL")
    bad_args = {"booking_date": date.today().isoformat(), "start_hour": 21, "end_hour": 22, "attendees": 4}
    res, _, _ = graph._dispatch_tool("check_room_availability", json.dumps(bad_args), _make_state(), tracer)
    assert res["error"] == "Validasi skema Pydantic gagal"

    unknown, _, _ = graph._dispatch_tool("tool_tidak_ada", "{}", _make_state(), tracer)
    assert "tidak dikenal" in unknown["error"]


def test_mcp_server_list_my_loans_and_get_room_detail(temp_env: Path):
    loans = mcp_server.list_my_loans("2301002")
    assert len(loans) == 1
    assert loans[0]["loan_id"] == "LN-SEED01"

    detail = mcp_server.get_room_detail("RM-C")
    assert detail["room_id"] == "RM-C"
    assert detail["capacity"] == 12

    missing = mcp_server.get_room_detail("RM-99")
    assert "error" in missing


# ---------------------------------------------------------------------------
# PRAKTIKUM 3: HITL (3.1), Policy single source (3.2), Days ahead (3.3), Faults & Idempotency (3.4)
# ---------------------------------------------------------------------------

def test_latihan_3_1_hitl_approve_room_and_reject_borrow(temp_env: Path):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    tracer = ExecutionTracer("THR-HITL")

    # Raka booking RM-C 09-12 (3 hours -> HITL)
    res_room, approval_room, pdf_room = graph._dispatch_tool(
        "book_meeting_room",
        json.dumps({
            "nim": "2301001",
            "room_id": "RM-C",
            "booking_date": tomorrow,
            "start_hour": 9,
            "end_hour": 12,
            "attendees": 10,
            "purpose": "Workshop AI",
        }),
        _make_state("THR-HITL", "2301001"),
        tracer,
    )
    assert res_room["status"] == "WAITING_APPROVAL"
    assert approval_room is not None
    assert pdf_room is None
    assert not any(b["room_id"] == "RM-C" for b in library_service.list_bookings(tomorrow))

    # Approve via librarian decision
    approved = library_service.resolve_pending_approval(approval_room["approval_id"], approved=True, note="Disetujui")
    assert approved["status"] == "APPROVED"
    assert approved["execution_result"]["booking_id"].startswith("BG-")
    assert any(b["room_id"] == "RM-C" for b in library_service.list_bookings(tomorrow))

    # Double resolution must fail
    with pytest.raises(library_service.BusinessRuleError):
        library_service.resolve_pending_approval(approval_room["approval_id"], approved=False)

    # Nadia (fine Rp12.000) borrowing BK-001 -> HITL -> Reject
    stock_before = library_service.search_books("BK-001")[0]["available_copies"]
    res_borrow, approval_borrow, _ = graph._dispatch_tool(
        "borrow_book",
        json.dumps({"nim": "2301002", "book_id": "BK-001"}),
        _make_state("THR-HITL", "2301002"),
        tracer,
    )
    assert res_borrow["status"] == "WAITING_APPROVAL"
    rejected = library_service.resolve_pending_approval(approval_borrow["approval_id"], approved=False, note="Lunasi denda")
    assert rejected["status"] == "REJECTED"
    assert library_service.search_books("BK-001")[0]["available_copies"] == stock_before


def test_latihan_3_2_max_room_duration_single_source_of_truth(temp_env: Path, monkeypatch):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    raka = {"nim": "2301001", "name": "Raka", "fine_amount": 0}
    settings = config.get_settings()

    # Default 2 hours: both guardrail and service reject 3-hour booking
    need, _ = evaluate_booking_guardrail(raka, 9, 12, tomorrow)
    assert need is True
    with pytest.raises(library_service.BusinessRuleError):
        library_service.book_room("2301001", "RM-A", tomorrow, 9, 12, 4, "Rapat proyek")

    # Updated to 3 hours: both guardrail and service allow 3-hour booking
    monkeypatch.setattr(settings, "max_room_duration_hours", 3.0)
    need, _ = evaluate_booking_guardrail(raka, 9, 12, tomorrow)
    assert need is False
    booking = library_service.book_room("2301001", "RM-A", tomorrow, 9, 12, 4, "Rapat proyek")
    assert booking["status"] == "CONFIRMED"
    assert booking["pdf_filename"].endswith(".pdf")


def test_latihan_3_3_max_booking_days_ahead_boundaries_and_dispatch(temp_env: Path):
    raka = {"nim": "2301001", "name": "Raka", "fine_amount": 0}
    day7 = (date.today() + timedelta(days=7)).isoformat()
    day8 = (date.today() + timedelta(days=8)).isoformat()
    day10 = (date.today() + timedelta(days=10)).isoformat()

    assert evaluate_booking_guardrail(raka, 9, 11, day7)[0] is False
    need8, reason8 = evaluate_booking_guardrail(raka, 9, 11, day8)
    assert need8 is True and "8 hari ke depan" in reason8

    need_bad, reason_bad = evaluate_booking_guardrail(raka, 9, 11, "besok")
    assert need_bad is True and "tidak valid" in reason_bad.lower()

    tracer = ExecutionTracer("THR-33")
    res, approval, _ = graph._dispatch_tool(
        "book_meeting_room",
        json.dumps({
            "nim": "2301001",
            "room_id": "RM-A",
            "booking_date": day10,
            "start_hour": 9,
            "end_hour": 11,
            "attendees": 4,
            "purpose": "Rapat jauh hari",
        }),
        _make_state("THR-33", "2301001"),
        tracer,
    )
    assert res["status"] == "WAITING_APPROVAL"
    assert approval is not None
    assert "hari ke depan" in res["reason"]


def test_latihan_3_4_fault_injection_retry_and_recovery(temp_env: Path):
    library_service.set_fault("catalog_api", True)
    tracer = ExecutionTracer("THR-FAULT-1")
    res_cat, _, _ = graph._dispatch_tool("search_books", json.dumps({"query": "Clean Code"}), _make_state(), tracer)
    assert res_cat["error"] == "SERVICE_UNAVAILABLE"
    assert tracer.retries_count == 1
    assert any("Retry search_books" in s["title"] for s in tracer.steps)

    library_service.set_fault("booking_api", True)
    tracer2 = ExecutionTracer("THR-FAULT-2")
    res_bk, _, _ = graph._dispatch_tool(
        "check_room_availability",
        json.dumps({"booking_date": date.today().isoformat(), "start_hour": 9, "end_hour": 11, "attendees": 4}),
        _make_state(),
        tracer2,
    )
    assert res_bk["error"] == "SERVICE_UNAVAILABLE"
    assert tracer2.retries_count == 1

    # Transient fault recovery on second attempt
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise library_service.ServiceUnavailableError("503 sementara")
        return {"ok": True}

    tracer3 = ExecutionTracer("THR-FAULT-3")
    recovered = graph._run_with_retry(flaky, tracer3, "search_books", max_attempts=2)
    assert recovered == {"ok": True}
    assert tracer3.retries_count == 1


def test_latihan_3_4_dispatch_idempotency_borrow_and_room(temp_env: Path):
    tracer = ExecutionTracer("THR-IDEM")
    payload_borrow = json.dumps({"nim": "2301001", "book_id": "BK-001"})
    r1, _, _ = graph._dispatch_tool("borrow_book", payload_borrow, _make_state(), tracer)
    r2, _, _ = graph._dispatch_tool("borrow_book", payload_borrow, _make_state(), tracer)
    assert r1["idempotent_replay"] is False
    assert r2["idempotent_replay"] is True
    assert r1["loan_id"] == r2["loan_id"]
    assert library_service.search_books("BK-001")[0]["available_copies"] == 1

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    payload_room = json.dumps({
        "nim": "2301001",
        "room_id": "RM-A",
        "booking_date": tomorrow,
        "start_hour": 9,
        "end_hour": 11,
        "attendees": 4,
        "purpose": "Diskusi tugas",
    })
    b1, _, _ = graph._dispatch_tool("book_meeting_room", payload_room, _make_state(), tracer)
    b2, _, _ = graph._dispatch_tool("book_meeting_room", payload_room, _make_state(), tracer)
    assert b1["idempotent_replay"] is False
    # Catatan temuan arsitektur pada graph.py: _dispatch_tool memanggil check_room_availability
    # lebih dulu sebelum library_service.book_room, sehingga replay identik via tool dispatch
    # terdeteksi sebagai CONFLICT sebelum menyentuh cek idempotency di lapisan layanan.
    assert b2["status"] == "CONFLICT"

    # Di lapisan layanan langsung (library_service.book_room), idempotency key mencegah booking ganda.
    b3 = library_service.book_room("2301001", "RM-A", tomorrow, 9, 11, 4, "Diskusi tugas")
    assert b3["idempotent_replay"] is True
    assert b3["booking_id"] == b1["booking_id"]
