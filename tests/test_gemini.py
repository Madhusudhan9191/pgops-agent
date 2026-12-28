import pytest
import gemini_demo as g


def test_demo():
    answers = iter(["payment","request_reconciliation"])
    assert g.run("dummy",query=lambda *args: next(answers))["status"]=="awaiting_approval"


def test_wrong_action():
    answers = iter(["payment","schedule_inspection"])
    assert g.run("dummy",query=lambda *args: next(answers))["status"]=="blocked"


def test_mismatch():
    with pytest.raises(RuntimeError,match="Manual review"):
        g.run("dummy",query=lambda *args:"other")


@pytest.mark.parametrize("code", [429,403,200])
def test_failure(monkeypatch,code):
    class Response:
        status_code=code
        def json(self):
            return {}
    monkeypatch.setattr(g.requests,"post",lambda *args,**kwargs:Response())
    with pytest.raises(RuntimeError):
        g.run("dummy")

@pytest.mark.parametrize("codes", [[503,200],[503]*4,[403],[429]])
def test_retry_budget(monkeypatch,codes):
    delays=[]
    replies=iter(codes)
    monkeypatch.setattr(g.time,"sleep",delays.append)
    def post(*args,**kwargs):
        r=g.requests.Response()
        r.status_code=next(replies)
        r._content=g.json.dumps({"candidates":[{"content":{"parts":[{"text":g.json.dumps({"choice":"payment"})}]}}]}).encode()
        return r
    monkeypatch.setattr(g.requests,"post",post)
    if codes[-1]==200:
        assert g.ask("dummy","classify","example",["payment"])=="payment"
    else:
        with pytest.raises(RuntimeError,match=str(codes[-1])):
            g.ask("dummy","classify","example",["payment"])
    assert len(delays)==len(codes)-1
    assert all(2**i <= d < 2**i+1 for i,d in enumerate(delays))

@pytest.mark.parametrize("choice", [True,False,"yes"])
def test_live_review_path(choice):
    answers=iter(["payment","request_reconciliation"])
    result=g.run("dummy",query=lambda *a:next(answers),review=lambda *a:choice)
    assert result["status"]==("completed" if choice is True else "rejected")
    if choice is True:
        assert result["receipt"]["simulated"] is True
        assert result["receipt"]["action"]=="request_reconciliation"
    else:
        assert result["receipt"] is None

def test_guard_before_review():
    answers=iter(["payment","schedule_inspection"])
    result=g.run("dummy",query=lambda *a:next(answers),review=lambda *a:pytest.fail())
    assert result["status"]=="blocked" and result["receipt"] is None
