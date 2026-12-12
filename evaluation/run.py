import csv
import json
import statistics
from pathlib import Path
from time import perf_counter_ns

from app.agent import local

CASES = {
    "bug": [
        "Orders disappear on refresh",
        "Search fails intermittently",
        "Blank chart after login",
        "Payment mismatch",
        "We need to fix the crash",
    ],
    "configuration": [
        "Permission denied for supervisors",
        "Notifications disabled",
        "Timezone setting incorrect",
        "Team cannot access billing",
        "Quota exhausted",
    ],
    "feature": [
        "Add spreadsheet export",
        "We need batch invitations",
        "Introduce bulk uploads",
        "Can you build a weekly digest?",
        "Support QR receipts",
    ],
    "enhancement": [
        "Improve sorting",
        "Make filters faster",
        "Enhance our reports",
        "Reduce search latency",
        "Simplify checkout",
    ],
    "duplicate": [
        "Duplicate of payroll outage",
        "Repeated invoice request",
        "Same issue as yesterday",
        "Duplicate error report",
        "Already tracked in case 12",
    ],
}


def run():
    labels = list(CASES)
    matrix = {k: dict.fromkeys(labels, 0) for k in labels}
    rows = []
    for label, examples in CASES.items():
        for text in examples:
            start = perf_counter_ns()
            d = local(text)
            rows.append(
                {
                    "text": text,
                    "expected": label,
                    "actual": d.category,
                    "question": d.question,
                    "microseconds": (perf_counter_ns() - start) / 1000,
                }
            )
            matrix[label][d.category] += 1
    metrics = {}
    for k in labels:
        tp = matrix[k][k]
        predicted = sum(row[k] for row in matrix.values())
        actual = sum(matrix[k].values())
        metrics[k] = {
            "precision": tp / max(predicted, 1),
            "recall": tp / actual,
            "f1": 2 * tp / (actual + predicted),
        }
    times = sorted(r["microseconds"] for r in rows)
    return {
        "mode": "offline rules",
        "n": len(rows),
        "accuracy": sum(matrix[k][k] for k in labels) / len(rows),
        "macro_f1": statistics.mean(m["f1"] for m in metrics.values()),
        "metrics": metrics,
        "matrix": matrix,
        "median_us": statistics.median(times),
        "mean_us": statistics.mean(times),
        "p95_us": times[-2],
    }, rows


if __name__ == "__main__":
    summary, rows = run()
    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (base / "traces.csv").open("w", newline="", encoding="utf8") as handle:
        out = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    print(summary)
