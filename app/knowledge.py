import re
from datetime import UTC, datetime
from functools import lru_cache
from uuid import uuid4

from app.events import event


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2", local_files_only=True
    )


@lru_cache(maxsize=256)
def document_vector(text):
    return encoder().encode(text, normalize_embeddings=True)


def publish(db, source, text, scope="shared"):
    docs = db.find("knowledge", parent=scope)
    v = sum(d["source"] == source for d in docs) + 1
    db.put(
        "knowledge",
        uuid4().hex,
        {
            "scope": scope,
            "source": source,
            "text": text[:1600],
            "version": v,
            "date": datetime.now(UTC).isoformat(),
        },
        scope,
    )


def tokens(text):
    return set(re.findall(r"\w{3,}", text.lower()))


def retrieve(db, user, query):
    latest = {}
    for scope in ("shared", user):
        for doc in db.find("knowledge", parent=scope):
            latest[scope, doc["source"]] = doc
    docs = list(latest.values())
    if not docs:
        return []
    try:
        import faiss
        import numpy as np

        vectors = np.stack(
            [encoder().encode(query, normalize_embeddings=True)]
            + [document_vector(d["text"]) for d in docs]
        )
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors[1:])
        scores, ids = index.search(vectors[:1], min(len(docs), 3))
        event("semantic_retrieval")
        return [
            docs[i] for score, i in zip(scores[0], ids[0], strict=True) if score > 0.45
        ]
    except (ImportError, OSError, RuntimeError):
        event("lexical_fallback")
        terms = tokens(query)
        matches = sorted(
            docs, key=lambda d: len(terms & tokens(d["text"])), reverse=True
        )
        return [d for d in matches if terms & tokens(d["text"])][:3]


def duplicate_candidates(db, owner, case, query):
    terms = tokens(query)
    found = []
    for other in db.find("workflows", parent=owner):
        if other["id"] == case:
            continue
        words = tokens(other["original"])
        score = len(words & terms) / max(1, len(words | terms))
        if score >= 0.6:
            found.append(
                {"id": other["id"], "status": other["status"], "score": round(score, 2)}
            )
    return found[:3]
