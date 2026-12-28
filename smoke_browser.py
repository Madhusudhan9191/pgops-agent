import os,sys,tempfile,subprocess,time,requests,socket
from pathlib import Path
from playwright.sync_api import sync_playwright
import review_store as store
import gemini_demo as g
with tempfile.TemporaryDirectory() as tmp:
    store.DB=Path(tmp)/"isolated.db"
    answers=iter(["payment","check_invoice_ledger","check_settlement","finish","request_reconciliation"])
    store.save(g.run("dummy",query=lambda *a:next(answers),multi=True))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    env=dict(os.environ,PGOPS_DB=str(store.DB),PGOPS_VIEWER_TOKEN="v"*40,PGOPS_REVIEWER_TOKEN="r"*40)
    p=subprocess.Popen([sys.executable,"-m","uvicorn","review_api:app","--port",str(port),"--log-level","error"],env=env)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-proxy-server"])
            page=browser.new_page()
            page.set_default_timeout(5000)
            for i in range(40):
                try:
                    if requests.get(url,timeout=1).ok: break
                except requests.RequestException: time.sleep(.25)
            for key,width in [("v",390),("r",1280)]:
                page.set_viewport_size(dict(width=width,height=850))
                page.goto(url)
                print(page.url,page.content()[:300],flush=True)
                page.fill("#token",key*40)
                page.click("form button")
                page.wait_for_selector("article h2")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert page.locator("footer button").count()==(0 if key=="v" else 2)
            page.on("dialog",lambda d:d.accept())
            page.click("footer button:last-child")
            page.wait_for_selector("mark:text('Rejected')")
            assert store.history()[0]["status"]=="rejected"
            browser.close()
            print("PASS mobile viewer, desktop reviewer, rejection persisted")
    finally:
        p.terminate()
        p.wait()

