import json
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI


def total(rows: list, mode: str) -> int:
    if mode == "unique":
        return sum({r[0]: r[1] for r in rows if r[2] == "paid"}.values())
    if mode == "paid":
        return sum(r[1] for r in rows if r[2] == "paid")
    return sum(r[1] for r in rows)


def dispatch(rows: list, settings: dict) -> dict:
    """Count what one WhatsApp dispatch pass would send without mutating records."""
    queued = [r for r in rows if r[2] == "queued"]
    ready = bool(settings.get("template_id"))
    return {
        "delivered": sum(r[2] == "delivered" for r in rows),
        "queued": len(queued),
        "template_configured": ready,
        "would_send": len(queued) if ready else 0,
    }


def service(db_path, log, cutoff=19, policy=19, strategies=None):
    strategies = strategies or Path(__file__).parent
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript("""CREATE TABLE ledger(tx TEXT,amount INT,status TEXT,customer TEXT,agent TEXT);
 INSERT INTO ledger VALUES ('T1',100,'paid','C1','A1'),('T1',100,'paid','C1','A1'),('T2',50,'paid','C2','A2'),('T3',30,'pending','C1','A1');
 CREATE TABLE delivery(message TEXT,customer TEXT,status TEXT);
 INSERT INTO delivery VALUES('M1','C1','delivered'),('M2','C2','queued'),('M3','C1','queued');""")
    api = FastAPI()

    @api.get("/totals")
    def totals():
        with closing(sqlite3.connect(db_path)) as db:
            rows = db.execute("SELECT * FROM ledger").fetchall()
        log.write_text(f"aggregation received {len(rows)} records")
        return {
            k: total(rows, (strategies / (k + ".mode")).read_text().strip())
            for k in ("collections", "report")
        }

    @api.get("/calls/{hour}")
    def calls(hour: int):
        allowed = hour < cutoff
        log.write_text(f"hour={hour} allowed={allowed}")
        return {"allowed": allowed, "cutoff": cutoff, "policy": policy}

    @api.get("/deliveries")
    def deliveries():
        settings = json.loads((strategies / "whatsapp.json").read_text())
        with closing(sqlite3.connect(db_path)) as db:
            rows = db.execute("SELECT * FROM delivery").fetchall()
        result = dispatch(rows, settings)
        log.write_text(
            f"dispatch queued={result['queued']} "
            + (
                "sending"
                if result["template_configured"]
                else "skipped: template_id missing"
            )
        )
        return result

    return api
