from app.agent.guardrails import evaluate_booking_guardrail, evaluate_borrow_guardrail


def test_borrow_guardrail_flags_fine():
    need_hitl, reason = evaluate_borrow_guardrail(
        {"nim": "2301002", "name": "Nadia", "fine_amount": 12000, "active_loans_count": 1},
        {"book_id": "BK-001"},
    )
    assert need_hitl is True
    assert "denda" in reason.lower()


def test_borrow_guardrail_allows_clean_member():
    need_hitl, reason = evaluate_borrow_guardrail(
        {"nim": "2301001", "name": "Raka", "fine_amount": 0, "active_loans_count": 0},
        {"book_id": "BK-001"},
    )
    assert need_hitl is False
    assert reason == ""


def test_booking_guardrail_flags_over_two_hours():
    need_hitl, reason = evaluate_booking_guardrail(
        {"nim": "2301001", "name": "Raka", "fine_amount": 0},
        start_hour=9,
        end_hour=12,
    )
    assert need_hitl is True
    assert "durasi" in reason.lower()


def test_booking_guardrail_allows_two_hours_clean():
    need_hitl, reason = evaluate_booking_guardrail(
        {"nim": "2301001", "name": "Raka", "fine_amount": 0},
        start_hour=9,
        end_hour=11,
    )
    assert need_hitl is False
    assert reason == ""
