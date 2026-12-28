"""PGOps pilot: synthetic incident records and allowlisted tools."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Incident:
    id: str
    category: str
    description: str
    evidence: str
    target: str


INCIDENTS = {
    "PG-001": Incident("PG-001", "maintenance", "Room AC not cooling", "AC inspection overdue; technician available.", "maintenance"),
    "PG-002": Incident("PG-002", "payment", "Tenant reports duplicate rent debit", "Two payment records share the same invoice; reconciliation pending.", "finance"),
    "PG-003": Incident("PG-003", "safety", "Sparking electrical socket", "Tenant reports active sparking; electrical inspection required.", "safety"),
    "PG-004": Incident("PG-004", "other", "Complaint without further information", "No supporting information.", "support"),
}

# These are illustrative policies, not company policies.
POLICIES = {
    "maintenance": ("schedule_inspection", "maintenance"),
    "payment": ("request_reconciliation", "finance"),
    "safety": ("escalate_for_human_review", "safety"),
    "other": ("request_information", "support"),
}


def get_incident(incident_id: str) -> dict:
    from dataclasses import asdict
    if incident_id not in INCIDENTS:
        raise ValueError("Unknown incident")
    return asdict(INCIDENTS[incident_id])


def lookup_policy(category: str) -> dict:
    if category not in POLICIES:
        raise ValueError("Unknown policy")
    action, team = POLICIES[category]
    return {"category": category, "allowed_action": action, "team": team}
