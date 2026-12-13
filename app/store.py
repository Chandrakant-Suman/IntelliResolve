import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from typing import Literal, get_args
from uuid import uuid4

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

from app.config import Settings
from app.events import correlation

Kind = Literal[
    "users",
    "conversations",
    "messages",
    "issues",
    "workflows",
    "evidence",
    "prds",
    "tickets",
    "approvals",
    "audit",
    "knowledge",
    "evaluations",
    "tasks",
    "feedback",
    "budget",
    "remote",
]


class Store:
    def __init__(self, cfg: Settings):
        self.path = cfg.sqlite_path
        self.client = None
        if cfg.database == "mongo":
            self.client = MongoClient(
                cfg.mongodb_uri.get_secret_value(),
                serverSelectionTimeoutMS=3000,
                timeoutMS=5000,
            )
            self.docs = self.client[cfg.database_name].records
            self.docs.create_index([("kind", 1), ("key", 1)], unique=True)
            self.docs.create_index([("kind", 1), ("parent", 1), ("created", 1)])
        else:
            with closing(sqlite3.connect(self.path)) as db:
                db.executescript("""CREATE TABLE IF NOT EXISTS records(kind TEXT,key TEXT,parent TEXT,created TEXT,data TEXT,PRIMARY KEY(kind,key));
    CREATE INDEX IF NOT EXISTS lookup ON records(kind,parent,created);""")

    def ready(self) -> bool:
        if self.client is not None:
            return bool(self.client.admin.command("ping")["ok"])
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("SELECT key FROM records LIMIT 1")
            return True

    def close(self):
        if self.client is not None:
            self.client.close()

    def put(
        self,
        kind: Kind,
        key: str,
        data: dict,
        parent: str = "",
        *,
        replace: bool = False,
    ):
        if kind not in get_args(Kind) or (replace and kind == "audit"):
            raise ValueError("Invalid record operation")
        item = {
            "kind": kind,
            "key": key,
            "parent": parent,
            "created": datetime.now(UTC).isoformat(),
            "data": data,
        }
        if self.client is not None:
            if replace:
                self.docs.replace_one({"kind": kind, "key": key}, item, upsert=True)
            else:
                self.docs.insert_one(item)
        else:
            with closing(sqlite3.connect(self.path)) as db, db:
                sql = "INSERT INTO records VALUES(?,?,?,?,?)"
                if replace:
                    sql += " ON CONFLICT(kind,key) DO UPDATE SET data=excluded.data,parent=excluded.parent"
                db.execute(sql, (kind, key, parent, item["created"], json.dumps(data)))

    def find(
        self, kind: Kind, *, key: str | None = None, parent: str | None = None
    ) -> list[dict]:
        query = {
            k: v
            for k, v in {"kind": kind, "key": key, "parent": parent}.items()
            if v is not None
        }
        if self.client is not None:
            return [r["data"] for r in self.docs.find(query).sort("created", 1)]
        with closing(sqlite3.connect(self.path)) as db:
            # Column names come only from the fixed keys above; values are bound.
            where = " AND ".join(k + "=?" for k in query)
            sql = f"SELECT data FROM records WHERE {where} ORDER BY created"  # nosec B608
            return [json.loads(r[0]) for r in db.execute(sql, tuple(query.values()))]

    def reserve(self, limit: int) -> bool:
        day = datetime.now(UTC).date().isoformat()
        for i in range(len(self.find("budget", parent=day)), limit):
            try:
                self.put("budget", f"{day}/{i}", {}, day)
            except (sqlite3.IntegrityError, DuplicateKeyError):
                continue
            return True
        return False

    def audit(
        self,
        actor: str,
        action: str,
        target: str,
        outcome: str,
        *,
        before=None,
        after=None,
        evidence=(),
        approval=None,
    ):
        self.put(
            "audit",
            uuid4().hex,
            {
                "actor": actor,
                "action": action,
                "target": target,
                "outcome": outcome,
                "before": before,
                "after": after,
                "evidence": list(evidence),
                "approval": approval,
                "correlation": correlation.get(),
                "timestamp": datetime.now(UTC).isoformat(),
            },
            target,
        )
