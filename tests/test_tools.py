import pytest
import subprocess, sys, os, json
from pathlib import Path
import gemini_demo as g
import review_store as store

@pytest.mark.parametrize("case,cat,tool,action",[
    ("PG-001","maintenance","check_service_log","schedule_inspection"),
    ("PG-002","payment","check_invoice_ledger","request_reconciliation"),
    ("PG-003","safety","check_hazard_reports","escalate_for_human_review"),
    ("PG-004","other","check_intake_details","request_information")])
def test_tools(case,cat,tool,action):
    answers=iter([cat,tool,action])
    inputs=[]
    def query(key,purpose,data,choices):
        inputs.append(data)
        return next(answers)
    result=g.run("fake",case,query,tools=True)
    assert result["source"]==tool and tool in result["trace"]
    if case=="PG-003":
        assert not inputs and "safety_rule" in result["trace"]
    else:
        assert inputs[2][-1]==result["proposal"]["evidence"]
    assert result["status"]=="awaiting_approval"

@pytest.mark.parametrize("tool",["check_service_log","send_money",None])
def test_wrong_source(tool):
    answers=iter(["payment",tool])
    with pytest.raises(RuntimeError,match="Manual review"):
        g.run("fake",query=lambda *a:next(answers),tools=True)

def test_separate_process(tmp_path,monkeypatch):
    monkeypatch.setattr(store,"DB",tmp_path/"isolated.db")
    answers=iter(["payment","check_invoice_ledger","request_reconciliation"])
    record=g.run("secret-placeholder",query=lambda *a:next(answers),tools=True)
    store.save(record)
    code="""import review_store as s,sys
s.DB=sys.argv[1]
s.review(sys.argv[2],lambda *args:True)
"""
    subprocess.run([sys.executable,"-c",code,str(store.DB),record["run_id"]],check=True)
    row=store.history()[0]
    assert row["receipt"]["simulated"] and row["source"]=="check_invoice_ledger"
    assert "secret-placeholder" not in json.dumps(row)
