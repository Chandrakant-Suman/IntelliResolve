from evaluation.run import run


def test_report():
    result, rows = run()
    assert len(rows) == 55
    for dataset, size in (("development", 25), ("holdout", 30)):
        subset = [r for r in rows if r["dataset"] == dataset]
        summary = result[dataset]
        assert summary["n"] == len(subset) == size
        correct = sum(r["actual"] == r["expected"] for r in subset)
        assert summary["accuracy"] == correct / size
        assert sum(sum(row.values()) for row in summary["matrix"].values()) == size
