from evaluation.run import run


def test_report():
    result, rows = run()
    assert len(rows) == 25
    assert result["accuracy"] == sum(r["actual"] == r["expected"] for r in rows) / 25
    assert all(sum(row.values()) == 5 for row in result["matrix"].values())
