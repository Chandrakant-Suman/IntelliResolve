"""One-way, non-overwriting copy. Pause the SQLite API before switching storage."""

import json
import sqlite3
from collections import Counter
from contextlib import closing
from uuid import uuid4

from app.config import Settings
from app.store import Store


def copy_records(source, destination):
    rows = source.execute(
        "SELECT kind,key,parent,created,data FROM records ORDER BY created"
    ).fetchall()
    counts = Counter()
    for kind, key, parent, created, data in rows:
        identity = {"kind": kind, "key": key}
        document = {
            **identity,
            "parent": parent,
            "created": created,
            "data": json.loads(data),
        }
        destination.update_one(identity, {"$setOnInsert": document}, upsert=True)
        if destination.find_one(identity, {"_id": 0}) != document:
            raise RuntimeError("Existing record differs. Keep SQLite selected.")
        counts[kind] += 1
    if destination.count_documents({}) != len(rows):
        raise RuntimeError(
            "Destination contains unrelated records. Review before switching."
        )
    return counts


def migrate(cfg: Settings):
    if cfg.database != "sqlite" or not cfg.mongodb_uri or not cfg.sqlite_path.is_file():
        raise ValueError("Select an existing SQLite source and provide MONGODB_URI.")
    mongo = cfg.model_copy(update={"database": "mongo"})
    key = uuid4().hex
    with closing(Store(mongo)) as db:
        db.put("evaluations", key, {"synthetic": True})
    with closing(Store(mongo)) as db:
        if db.find("evaluations", key=key) != [{"synthetic": True}]:
            raise RuntimeError("Atlas reconnect verification failed")
        db.docs.delete_one(
            {"key": key, "kind": "evaluations", "data": {"synthetic": True}}
        )
        with closing(sqlite3.connect(cfg.sqlite_path)) as src:
            src.execute("BEGIN IMMEDIATE")
            return copy_records(src, db.docs)


if __name__ == "__main__":
    try:
        print("Verified records by type", dict(migrate(Settings())))
    except Exception as exc:  # noqa: BLE001 - redact connection details at CLI boundary
        raise SystemExit(
            f"Copy stopped ({type(exc).__name__}). Keep SQLite active."
        ) from None
