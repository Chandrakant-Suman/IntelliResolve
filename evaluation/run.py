"""Score the offline classifier on the development and held-out datasets."""

import csv
import json
import statistics
from pathlib import Path
from time import perf_counter_ns

from app.agent import local

BASE = Path(__file__).parent
LABELS = ["bug", "configuration", "feature", "enhancement", "duplicate"]


def load(name: str) -> dict[str, list[str]]:
    data = json.loads((BASE / "datasets" / f"{name}.json").read_text(encoding="utf8"))
    return data["cases"]


def evaluate(cases: dict[str, list[str]], dataset: str):
    matrix = {k: dict.fromkeys(LABELS, 0) for k in LABELS}
    rows = []
    for label, examples in cases.items():
        for text in examples:
            start = perf_counter_ns()
            d = local(text)
            rows.append(
                {
                    "dataset": dataset,
                    "text": text,
                    "expected": label,
                    "actual": d.category,
                    "confidence": d.confidence,
                    "question": d.question,
                    "microseconds": (perf_counter_ns() - start) / 1000,
                }
            )
            matrix[label][d.category] += 1
    metrics = {}
    for k in LABELS:
        tp = matrix[k][k]
        predicted = sum(row[k] for row in matrix.values())
        actual = sum(matrix[k].values())
        metrics[k] = {
            "precision": tp / max(predicted, 1),
            "recall": tp / max(actual, 1),
            "f1": 2 * tp / max(actual + predicted, 1),
        }
    times = sorted(r["microseconds"] for r in rows)
    return {
        "n": len(rows),
        "accuracy": sum(matrix[k][k] for k in LABELS) / len(rows),
        "macro_f1": statistics.mean(m["f1"] for m in metrics.values()),
        "metrics": metrics,
        "matrix": matrix,
        "median_us": statistics.median(times),
        "p95_us": times[max(0, round(0.95 * len(times)) - 1)],
    }, rows


def run():
    summary = {"mode": "offline rules"}
    rows = []
    for dataset in ("development", "holdout"):
        summary[dataset], found = evaluate(load(dataset), dataset)
        rows += found
    return summary, rows


if __name__ == "__main__":
    summary, rows = run()
    (BASE / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (BASE / "traces.csv").open("w", newline="", encoding="utf8") as handle:
        out = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    for dataset in ("development", "holdout"):
        result = summary[dataset]
        print(
            dataset,
            result["n"],
            round(result["accuracy"], 3),
            round(result["macro_f1"], 3),
        )
