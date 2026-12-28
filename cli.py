import argparse
import json
from workflow import SimulatedActions, build_workflow, resume, start

parser = argparse.ArgumentParser()
parser.add_argument("incident_id")
parser.add_argument("--local", action="store_true", help="Compare offline model with recorded category")
args = parser.parse_args()
if args.local:
    from tools_layer import get_incident
    from local_model import classify
    case = get_incident(args.incident_id)
    suggestion = classify(case["description"])
    print("Offline model suggests", suggestion, "| Recorded category", case["category"])
    if suggestion != case["category"]:
        print("Category mismatch. Manual review required. No action taken.")
        raise SystemExit(2)
ledger = SimulatedActions()
graph = build_workflow(ledger)
config, state = start(graph, args.incident_id)
print(json.dumps(state["proposal"], indent=2))
if state["decision"] == "awaiting_approval":
    approved = input("Approve simulated action? Type APPROVE: ").strip() == "APPROVE"
    state = resume(graph, config, approved)
print(json.dumps({"decision": state["decision"], "receipt": state.get("receipt"), "trace": state["trace"]}, indent=2))

