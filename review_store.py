"""Persist the review boundary only. No credentials or prompts stored."""
import json
import sqlite3
from pathlib import Path
from contextlib import closing
from workflow import validate_proposal

import os
DB = Path(os.getenv("PGOPS_DB",Path(__file__).with_name("reviews.sqlite3")))

def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, data TEXT NOT NULL)")
    return db

def save(record):
    with closing(connect()) as db, db:
        db.execute("INSERT INTO reviews(id,data) VALUES (?,?)",(record["run_id"],json.dumps(record)))

def history():
    with closing(connect()) as db:
        return [dict(created_utc=t, **json.loads(data)) for t,data in db.execute("SELECT created,data FROM reviews ORDER BY rowid DESC LIMIT 20")]

def read(db, uid):
    row = db.execute("SELECT data FROM reviews WHERE id=?", (uid,)).fetchone()
    if not row:
        raise RuntimeError("Unknown run ID")
    record = json.loads(row[0])
    if record["status"] != "awaiting_approval":
        raise RuntimeError("Run is already closed")
    return record

def review(uid, prompt):
    with closing(connect()) as db:
        shown = read(db,uid)
        approved = prompt(shown["incident_id"],dict(shown["proposal"])) is True
        with db:
            db.execute("BEGIN IMMEDIATE")
            r = read(db,uid)
            if r != shown:
                raise RuntimeError("Proposal changed. Review again.")
            r["trace"].append("human_review")
            r["status"]="rejected"
            if approved:
                r["status"]="blocked"
                if validate_proposal(r)["decision"]=="awaiting_approval":
                    r["receipt"]={"run_id":uid,"incident_id":r["incident_id"],
                                  "action":r["proposal"]["action"],"team":r["proposal"]["team"],"simulated":True}
                    r["trace"].append("simulate_action")
                    r["status"]="completed"
            db.execute("UPDATE reviews SET data=? WHERE id=?", (json.dumps(r),uid))
            return r

