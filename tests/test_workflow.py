import pytest
from workflow import SimulatedActions, build_workflow, start, resume


@pytest.mark.parametrize("case,action", [
    ("PG-001", "schedule_inspection"),
    ("PG-002", "request_reconciliation"),
    ("PG-003", "escalate_for_human_review"),
    ("PG-004", "request_information"),
])
def test_approved_scenarios(case, action):
    ledger = SimulatedActions()
    graph = build_workflow(ledger)
    config, paused = start(graph, case)
    assert paused["proposal"]["action"] == action
    assert paused["decision"] == "awaiting_approval"
    assert "__interrupt__" in paused
    assert ledger.count() == 0
    completed = resume(graph, config, True)
    assert completed["decision"] == "completed"
    assert completed["receipt"]["simulated"] is True
    assert ledger.count() == 1


def test_rejection():
    ledger = SimulatedActions()
    graph = build_workflow(ledger)
    cfg, _ = start(graph, "PG-001")
    assert resume(graph, cfg, False)["decision"] == "rejected"
    assert ledger.count() == 0


def test_truthy_value_not_approval():
    ledger = SimulatedActions()
    graph = build_workflow(ledger)
    cfg, _ = start(graph, "PG-001")
    assert resume(graph, cfg, "yes")["decision"] == "rejected"
    assert ledger.count() == 0


def test_unsafe_planner_blocked():
    ledger = SimulatedActions()
    graph = build_workflow(ledger, planner=lambda s: {"proposal": {"action": "refund_money", "team": "finance"}})
    _, result = start(graph, "PG-002")
    assert result["decision"] == "blocked"
    assert ledger.count() == 0


def test_idempotency():
    ledger = SimulatedActions()
    for _ in range(2):
        ledger.execute("run", "PG-001", "schedule_inspection", "maintenance")
    assert ledger.count() == 1
    with pytest.raises(ValueError):
        ledger.execute("run", "PG-001", "refund_money", "finance")


def test_unknown_incident():
    ledger = SimulatedActions()
    graph = build_workflow(ledger)
    with pytest.raises(ValueError, match="Unknown incident"):
        start(graph, "NOT-FOUND")
    assert ledger.count() == 0
