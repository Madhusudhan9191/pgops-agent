from benchmark import evaluate

def test_no_label_exposure():
    def query(key,purpose,data,choices):
        assert "maintenance" not in str(data)
        return "other" if isinstance(data,str) else "request_information"
    assert evaluate("staged",1,query=query)["correct"]==0

def test_stop_on_error():
    def unavailable(*args):
        raise RuntimeError("unavailable")
    result=evaluate("direct",16,query=unavailable)
    assert (result["attempted"],result["errors"],result["correct"])==(1,1,0)

def test_baseline():
    assert evaluate("rules",16)["hazards"]==4

def test_extend_resumes(tmp_path,monkeypatch):
    import extend_benchmark as e
    monkeypatch.chdir(tmp_path)
    calls=[]
    def fake(mode,n,key,start):
        calls.append((mode,start))
        return evaluate(mode,n,key,lambda *a:"other",start=start)
    monkeypatch.setattr(e,"evaluate",fake)
    e.extend("dummy")
    e.extend("dummy")
    assert len(calls)==32 and len(e.existing("staged"))==16
