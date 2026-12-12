"""Opt-in provider smoke tests. No external writes except the normal budget ledger."""

import json
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from app.agent import turn
from app.config import Settings
from app.store import Store

EXAMPLES = (
    ("bug", "Yesterday I could open saved orders. Now the same order shows error 500."),
    (
        "configuration",
        "Our supervisor disabled receipt emails in the preferences. Please turn them back on.",
    ),
    (
        "feature",
        "There is no way to export a CSV yet. Add a new export option for managers.",
    ),
    (
        "enhancement",
        "Our existing sorting control works but needs a faster way to toggle direction.",
    ),
    (
        "duplicate",
        "This is a duplicate of ticket 12. The same export request is already tracked there.",
    ),
)


def evaluate(cfg: Settings, budget: Store):
    if not cfg.free_tier_confirmed or cfg.evaluation_mode != "live":
        raise ValueError(
            "Live evaluation requires explicit live mode and free-tier confirmation"
        )

    class EvaluationStore(Store):
        def reserve(self, limit):
            return budget.reserve(limit)

    rows = []
    with TemporaryDirectory() as tmp:
        for i, (expected, text) in enumerate(EXAMPLES):
            # Isolate cases and never include historical user content in evaluation.
            settings = cfg.model_copy(
                update={
                    "database": "sqlite",
                    "sqlite_path": Path(tmp) / f"{i}.db",
                    "max_retries": 0,
                    "sandbox_mode": "disabled",
                }
            )
            if cfg.gemini_api_key and cfg.groq_api_key:
                if i % 2:
                    settings.gemini_api_key = None
                else:
                    settings.groq_api_key = None
            start = monotonic()
            with closing(EvaluationStore(settings)) as db:
                state = turn(db, settings, "evaluation", text)
            rows.append(
                {
                    "expected": expected,
                    "actual": state.get("decision", {}).get("category"),
                    "provider": state.get("mode", "unavailable"),
                    "status": state["status"],
                    "tokens": state.get("usage", {}).get("tokens"),
                    "elapsed_ms": round(1000 * (monotonic() - start)),
                }
            )
            if state["status"] == "deferred":
                break
    return {
        "mode": "live",
        "correct": sum(r["actual"] == r["expected"] for r in rows),
        "attempted": len(rows),
        "planned": len(EXAMPLES),
        "cases": rows,
    }


if __name__ == "__main__":
    cfg = Settings()
    if cfg.evaluation_mode != "live":
        raise SystemExit("Set EVALUATION_MODE=live for this process only.")
    with closing(Store(cfg)) as ledger:
        result = evaluate(cfg, ledger)
    path = Path("artifacts/live.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps(result))
