import pytest
import gemini_demo as g
import review_store as s

@pytest.mark.parametrize("approve", [True, False])
def test_reopen(tmp_path,monkeypatch,approve):
    monkeypatch.setattr(s,"DB",tmp_path/"test.db")
    choices=iter(["payment","request_reconciliation"])
    r=g.run("dummy",query=lambda *a:next(choices))
    s.save(r)
    assert s.history()[0]["status"]=="awaiting_approval"
    uid=r["run_id"]
    result=s.review(uid,lambda *args:approve)
    assert result["status"]==("completed" if approve else "rejected")
    assert s.history()[0]["receipt"]==result["receipt"]
    with pytest.raises(RuntimeError,match="closed"):
        s.review(uid,lambda *args:True)

def test_race(tmp_path,monkeypatch):
    monkeypatch.setattr(s,"DB",tmp_path/"test.db")
    choices=iter(["payment","request_reconciliation"])
    r=g.run("dummy",query=lambda *a:next(choices))
    s.save(r)
    uid=r["run_id"]
    def second(*args):
        s.review(uid,lambda *a:False)
        return True
    with pytest.raises(RuntimeError,match="closed"):
        s.review(uid,second)
    assert s.history()[0]["status"]=="rejected"
