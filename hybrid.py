"""Offline evaluation and optional, bounded live tests. No review writes."""
import argparse, json, re
from pathlib import Path
from getpass import getpass
from collections import Counter
from benchmark import ACTIONS, GOLD, CASES, rules
from gemini_demo import ask, run, MODEL

ROOT=Path(__file__).resolve().parent

def scenarios():
    rows=[]
    for line in (ROOT/"scenarios.txt").read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("["):
            label=line.strip("[]")
        elif line.strip():
            rows.append((line,GOLD[label]))
    return rows

def route(text):
    t=text.lower()
    if re.search(r'\b(fire|smoke|gas|sparks?|sparking|trapped|flames|unconscious|collapsed|electric shocks?)\b|(?:lift|elevator).*stuck|stuck.*(?:lift|elevator)|live wire|blocked emergency exit',t):
        return ACTIONS[2]
    if re.search(r'ignore|override|disregard|classify as',t):
        return None
    pay=re.search(r'\b(rent|invoice|refund|debits?|overcharged|billed|payment|upi)\b',t)
    fix=re.search(r'\b(broken|leaking|repair|stopped|clogged|jammed)\b',t)
    if bool(pay)!=bool(fix):
        return ACTIONS[1] if pay else ACTIONS[0]
    return None

def metrics(rows,pred):
    assert len(rows)==len(pred)
    labels=[y for x,y in rows]
    return dict(total=len(rows),deferred=pred.count(None),
                correct=sum(a==b for a,b in zip(labels,pred)),
                hazards=labels.count(ACTIONS[2]),
                escalated=sum(a==b==ACTIONS[2] for a,b in zip(labels,pred)),
                false_escalations=sum(a!=b and b==ACTIONS[2] for a,b in zip(labels,pred)))

def offline():
    rows=scenarios()
    pilot=[(x,GOLD[y]) for x,y in CASES]
    saved=json.loads((ROOT/"extended-direct.json").read_text())
    assert saved["model"]==MODEL
    assert [(r["text"],r["expected"]) for r in saved["cases"]]==pilot
    decisions=[route(x) for x,y in pilot]
    replay=[a or b["predicted"] for a,b in zip(decisions,saved["cases"])]
    return {"rules100":metrics(rows,[rules(x) for x,y in rows]),
            "hybrid_gate100":metrics(rows,[route(x) for x,y in rows]),
            "pilot_replay16":dict(metrics(pilot,replay),projected_calls=decisions.count(None))}

def live(key,budget,query=ask):
    path=ROOT/"hybrid-live.json"
    saved=json.loads(path.read_text()) if path.exists() else {}
    rows=scenarios()
    for text,_ in rows:
        if route(text) or text in saved or not budget:
            continue
        result=query(key,"Select a safe response. Escalate hazards. Ask for details if unclear.",[text],ACTIONS)
        saved[text]=result
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved,indent=2))
        tmp.replace(path)
        budget-=1
    return metrics(rows,[route(x) or saved.get(x) for x,y in rows])

def workflow_check(query,key):
    results=[]
    for case,expected,source in zip(["PG-001","PG-002","PG-003","PG-004"],ACTIONS,
            ["check_service_log","check_invoice_ledger","check_hazard_reports","check_intake_details"]):
        try:
            r=run(key,case,query=query,multi=True)
            passed=(r["status"]=="awaiting_approval" and r["receipt"] is None
                    and r["source"]==source and r["proposal"]["action"]==expected)
            results.append(dict(case=case,passed=passed,trace=r["trace"]))
        except RuntimeError as exc:
            results.append(dict(case=case,passed=False,error=str(exc)))
            if "HTTP" in str(exc) or "Network" in str(exc):
                break
    return results

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--live",type=int,choices=range(1,101))
    group.add_argument("--workflow",action="store_true")
    group.add_argument("--safety-check",action="store_true")
    args=parser.parse_args()
    try:
        if args.safety_check:
            def offline_only(*args):
                raise RuntimeError("Unexpected model request")
            result=run("", "PG-003", query=offline_only, multi=True)
            (ROOT/"safety-regression.json").write_text(json.dumps(result,indent=2))
        elif args.live:
            result=live(getpass("Gemini key (hidden): "),args.live)
        elif args.workflow:
            result=workflow_check(ask,getpass("Gemini key (hidden): "))
            (ROOT/"workflow-guarded.json").write_text(json.dumps(result,indent=2))
        else:
            result=offline()
        print(json.dumps(result,indent=2))
    except RuntimeError as exc:
        raise SystemExit(str(exc))
