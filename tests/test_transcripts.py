"""The agent transcript generator runs every scenario end to end."""

from scripts.agent_transcripts import ACCOUNTS, run


def test_transcript_covers_every_scenario_without_credentials():
    text = run(live=False)
    for n in range(1, 6):
        assert f"## Scenario {n}" in text
    assert text.index("## Scenario 3") < text.index("## Scenario 4")
    # Outcomes the scenarios must demonstrate.
    assert "| 2 | configuration | sandbox policy |" in text
    assert (
        "Blocked decisions"
        not in text.split("## Scenario 5")[0].split("Resolved decisions")[-1]
    )
    assert (
        "FAIL: Failed: reversed payment" in text
        and "PASS: All trusted cases passed" in text
    )
    assert "never dispatched" in text and "not reproduced at 18:00" in text
    assert "Traceback" not in text
    # Throwaway credentials are derived from names and must never be written.
    assert not any(name * 4 in text for name in ACCOUNTS)
