from datetime import date, timedelta
from app.agent.guardrails import evaluate_booking_guardrail as cek

RAKA = {"nim": "2301001", "name": "Raka", "fine_amount": 0}


def test_booking_terlalu_jauh_butuh_persetujuan():
    jauh = (date.today() + timedelta(days=10)).isoformat()
    need, reason = cek(RAKA, 9, 11, jauh)
    assert need is True
    assert "hari ke depan" in reason


def test_booking_besok_lolos():
    besok = (date.today() + timedelta(days=1)).isoformat()
    need, _ = cek(RAKA, 9, 11, besok)
    assert need is False