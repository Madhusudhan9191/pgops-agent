import pytest
from gemini_demo import run


def test_follow_up():
    answers=iter(["payment","check_invoice_ledger","check_settlement","check_open_tickets","request_reconciliation"])
    inputs=[]
    def choose(key,task,data,choices):
        inputs.append(data)
        return next(answers)
    result=run("dummy",query=choose,multi=True)
    assert "Settlement unverified" in inputs[2]["findings"]["check_invoice_ledger"]
    assert "pending authorization" in inputs[3]["findings"]["check_settlement"]
    assert "No reconciliation" in inputs[4][-1]
    assert result["status"]=="awaiting_approval" and len(inputs)==5
    assert result["trace"][1:4]==["check_invoice_ledger","check_settlement","check_open_tickets"]


@pytest.mark.parametrize("bad",["check_settlement","check_visit_slots","refund"])
def test_invalid_follow_up(bad):
    answers=iter(["payment","check_invoice_ledger","check_settlement",bad])
    with pytest.raises(RuntimeError,match="Invalid or repeated"):
        run("dummy",query=lambda *a:next(answers),multi=True)


def test_early_finish():
    answers=iter(["maintenance","check_service_log","finish","schedule_inspection"])
    r=run("dummy","PG-001",lambda *a:next(answers),multi=True)
    assert "check_visit_slots" not in r["trace"]
    assert r["status"]=="awaiting_approval"


def test_hazard_skips_optional_checks():
    answers=iter(["safety","check_hazard_reports","escalate_for_human_review"])
    r=run("dummy","PG-003",lambda *a:next(answers),multi=True)
    assert r["proposal"]["team"]=="safety"
