"""Local review API for synthetic PGOps proposals."""
import json
import os
import secrets
from contextlib import closing
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBearer
from pydantic import BaseModel, ConfigDict
import review_store as store

app = FastAPI(title="PGOps Review", version="1.0")
bearer = HTTPBearer(auto_error=False)


def role(auth=Depends(bearer)):
    keys = {name: os.getenv("PGOPS_"+name.upper()+"_TOKEN", "") for name in ("viewer","reviewer")}
    if len(set(keys.values())) != 2 or any(len(k)<32 for k in keys.values()):
        raise HTTPException(503,"Configure distinct access tokens")
    if auth:
        for name,key in keys.items():
            if secrets.compare_digest(key.encode(),auth.credentials.encode()):
                return name
    raise HTTPException(401,"Bearer token required",headers={"WWW-Authenticate":"Bearer"})


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve","reject"]


@app.get("/session")
def session(access=Depends(role)):
    return {"role":access}

@app.get("/runs")
def recent(access=Depends(role)):
    return store.history()


@app.get("/runs/{uid}")
def detail(uid: UUID, access=Depends(role)):
    with closing(store.connect()) as db:
        row=db.execute("SELECT created,data FROM reviews WHERE id=?", (str(uid),)).fetchone()
    if not row:
        raise HTTPException(404,"Unknown run ID")
    return dict(created_utc=row[0], **json.loads(row[1]))


@app.post("/runs/{uid}/decision")
def decide(uid: UUID, body: Decision, access=Depends(role)):
    if access!="reviewer":
        raise HTTPException(403,"Reviewer required")
    try:
        return store.review(str(uid),lambda *_:body.decision=="approve")
    except RuntimeError as error:
        raise HTTPException(404 if str(error)=="Unknown run ID" else 409,str(error)) from None


from fastapi.responses import FileResponse
from pathlib import Path

@app.get("/",include_in_schema=False)
def dashboard():
    return FileResponse(Path(__file__).with_name("dashboard.html"))


if __name__=="__main__":
    import uvicorn
    for name in ("VIEWER","REVIEWER"):
        token=secrets.token_urlsafe(32)
        os.environ["PGOPS_"+name+"_TOKEN"]=token
        print(name,"temporary token (keep private):",token,flush=True)
    uvicorn.run(app,host="127.0.0.1",port=8765)


