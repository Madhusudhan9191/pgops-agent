"""Synthetic read-only evidence sources scoped to the active incident."""
from tools_layer import lookup_policy
from workflow import traced

SOURCES = {
    "check_service_log": {"PG-001": "Inspection overdue. One maintenance technician available."},
    "check_invoice_ledger": {"PG-002": "Invoice INV-12 has two payment records. Settlement unverified."},
    "check_hazard_reports": {"PG-003": "Active sparking reported. No inspection recorded."},
    "check_intake_details": {"PG-004": "Complaint lacks a specific issue and location."},
}


def investigator_for(key, query):
    def investigate(state):
        case = state["incident_id"]
        tool = query(key, "Choose one read-only source to investigate this complaint.",
                     state["incident"]["description"], list(SOURCES))
        if not isinstance(tool, str) or tool not in SOURCES:
            raise RuntimeError("Unknown evidence tool. Manual review required.")
        evidence = SOURCES[tool].get(case)
        if not evidence:
            raise RuntimeError("No matching evidence for this case. Manual review required.")
        return {"investigation": {"policy": lookup_policy(state["triage"]["category"]),
                                  "evidence": evidence, "source": tool},
                "trace": traced(state, tool)}
    return investigate

FOLLOW_UP = {
    "check_open_tickets": {"PG-001": "No existing AC work order.", "PG-002": "No reconciliation in progress."},
    "check_visit_slots": {"PG-001": "Inspection slot available tomorrow. No booking made."},
    "check_settlement": {"PG-002": "INV-12 has one settled debit and one pending authorization. Duplicate charge unconfirmed."},
}


def multi_investigator(key, query):
    primary = investigator_for(key, query)

    def investigate(state):
        result = primary(state)
        details = result["investigation"]
        case = state["incident_id"]
        findings = {details["source"]: details["evidence"]}
        remaining = [name for name, records in FOLLOW_UP.items() if case in records]
        # Safety reports and incomplete complaints go straight to planning.
        while remaining:
            choices = remaining + ["finish"]
            selected = query(key, "Choose the most useful missing evidence. Check settlement when unverified. "
                             "Check existing work orders before scheduling. Choose finish when sufficient.",
                             {"complaint": state["incident"]["description"], "findings": dict(findings)}, choices)
            if selected == "finish":
                break
            if selected not in remaining:
                raise RuntimeError("Invalid or repeated tool. Manual review required.")
            remaining.remove(selected)
            findings[selected] = FOLLOW_UP[selected][case]
            result["trace"].append(selected)
        details["evidence"] = "\n".join(f"{name}: {fact}" for name, fact in findings.items())
        return result
    return investigate
