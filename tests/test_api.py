import pytest
from fastapi.testclient import TestClient
from review_api import app
import review_store as store
import gemini_demo as g

viewer={"Authorization":"Bearer "+"v"*40}
reviewer={"Authorization":"Bearer "+"r"*40}

@pytest.fixture
def session(tmp_path,monkeypatch):
    monkeypatch.setattr(store,"DB",tmp_path/"isolated.sqlite3")
    monkeypatch.setenv("PGOPS_VIEWER_TOKEN","v"*40)
    monkeypatch.setenv("PGOPS_REVIEWER_TOKEN","r"*40)
    answers=iter(["payment","request_reconciliation"])
    record=g.run("fake",query=lambda *a:next(answers))
    store.save(record)
    with TestClient(app) as client:
        yield client,"/runs/"+record["run_id"]

def test_read(session):
    c,path=session
    assert c.get("/runs").status_code==401
    assert c.get(path,headers={"Authorization":"Bearer wrong"}).status_code==401
    assert c.get(path,headers=viewer).json()==c.get("/runs",headers=reviewer).json()[0]
    assert c.get("/runs/00000000-0000-0000-0000-000000000000",headers=viewer).status_code==404

@pytest.mark.parametrize("decision,status",[("approve","completed"),("reject","rejected")])
def test_decide(session,decision,status):
    c,path=session
    url=path+"/decision"
    body={"decision":decision}
    assert c.post(url,json=body,headers=viewer).status_code==403
    assert c.post(url,json=dict(body,action="refund"),headers=reviewer).status_code==422
    assert c.post(url,json=body,headers=reviewer).json()["status"]==status
    assert c.get(path,headers=viewer).json()["status"]==status
    assert c.post(url,json=body,headers=reviewer).status_code==409

def test_missing_config(session,monkeypatch):
    monkeypatch.delenv("PGOPS_VIEWER_TOKEN")
    assert session[0].get("/runs",headers=reviewer).status_code==503
def test_dashboard_and_session(session):
    c,_=session
    assert "Review desk" in c.get("/").text
    assert c.get("/session",headers=viewer).json()=={"role":"viewer"}
    assert c.get("/session",headers=reviewer).json()=={"role":"reviewer"}
def test_seed_demo(session):
    import seed_demo
    c,_=session
    uid=seed_demo.seed()
    row=c.get("/runs/"+uid,headers=viewer).json()
    assert row["model"]=="scripted-demo"
    assert row["status"]=="awaiting_approval"
    assert row["receipt"] is None
