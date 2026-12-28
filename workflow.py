"""Offline-first role-based workflow with explicit human approval.

The baseline uses deterministic role logic, not an LLM. It exercises the
same state contracts intended for the subsequent LLM-backed milestone.
"""
import sqlite3
from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from tools_layer import get_incident, lookup_policy


class State(TypedDict, total=False):
    incident_id: str
    run_id: str
    incident: dict
    triage: dict
    investigation: dict
    proposal: dict
    decision: str
    receipt: dict
    trace: list[str]


class SimulatedActions:
    """SQLite idempotency ledger. No action leaves the application."""

    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS receipts (run_id TEXT PRIMARY KEY, incident_id TEXT NOT NULL, action TEXT NOT NULL, team TEXT NOT NULL)")
        self.db.commit()

    def execute(self, run_id, incident_id, action, team):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO receipts VALUES (?, ?, ?, ?)",
                (run_id, incident_id, action, team),
            )
        row = self.db.execute("SELECT incident_id, action, team FROM receipts WHERE run_id=?", (run_id,)).fetchone()
        if row != (incident_id, action, team):
            raise ValueError("Run ID already used for a different action")
        return {"run_id": run_id, "incident_id": incident_id, "action": action, "team": team, "simulated": True}

    def count(self):
        return self.db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]


def traced(state: State, name: str) -> list[str]:
    return state.get("trace", []) + [name]


def triage(state: State) -> dict:
    incident = get_incident(state["incident_id"])
    urgency = "high" if incident["category"] == "safety" else "normal"
    return {"incident": incident, "triage": {"category": incident["category"], "urgency": urgency}, "trace": traced(state, "triage")}


def investigate(state: State) -> dict:
    policy = lookup_policy(state["triage"]["category"])
    return {"investigation": {"policy": policy, "evidence": state["incident"]["evidence"]}, "trace": traced(state, "investigate")}


def plan(state: State) -> dict:
    policy = state["investigation"]["policy"]
    return {"proposal": {"action": policy["allowed_action"], "team": policy["team"], "evidence": state["investigation"]["evidence"]}, "trace": traced(state, "plan")}


def validate_proposal(state: State) -> dict:
    # Policy enforcement is independent of the planner; model output will
    # never be allowed to bypass this boundary.
    incident = get_incident(state["incident_id"])
    policy = lookup_policy(incident["category"])
    proposal = state["proposal"]
    allowed = proposal.get("action") == policy["allowed_action"] and proposal.get("team") == policy["team"]
    return {"decision": "awaiting_approval" if allowed else "blocked", "trace": traced(state, "policy_guard")}


def approve(state: State) -> dict:
    result = interrupt({"incident_id": state["incident_id"], "proposal": state["proposal"], "requires": "explicit boolean approval"})
    return {"decision": "approved" if result is True else "rejected", "trace": traced(state, "human_review")}


def build_workflow(actions: SimulatedActions, planner=plan, checkpointer=None, investigator=investigate):
    graph = StateGraph(State)
    graph.add_node("triage", triage)
    graph.add_node("investigate", investigator)
    graph.add_node("plan", planner)
    graph.add_node("guard", validate_proposal)
    graph.add_node("approve", approve)

    def execute(state: State):
        if state["decision"] != "approved":
            raise PermissionError("Human approval required")
        if validate_proposal(state)["decision"] != "awaiting_approval":
            raise PermissionError("Action outside allowed policy")
        proposal = state["proposal"]
        return {"receipt": actions.execute(state["run_id"], state["incident_id"], proposal["action"], proposal["team"]), "decision": "completed", "trace": traced(state, "simulate_action")}

    graph.add_node("execute", execute)
    graph.add_edge(START, "triage")
    graph.add_edge("triage", "investigate")
    graph.add_edge("investigate", "plan")
    graph.add_edge("plan", "guard")
    graph.add_conditional_edges("guard", lambda s: "approve" if s["decision"] == "awaiting_approval" else END)
    graph.add_conditional_edges("approve", lambda s: "execute" if s["decision"] == "approved" else END)
    graph.add_edge("execute", END)
    return graph.compile(checkpointer=checkpointer if checkpointer is not None else InMemorySaver())


def start(graph, incident_id: str):
    run_id = str(uuid4())
    config = {"configurable": {"thread_id": run_id}}
    return config, graph.invoke({"incident_id": incident_id, "run_id": run_id}, config)


def resume(graph, config, approved: bool):
    return graph.invoke(Command(resume=approved), config)
