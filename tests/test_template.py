from scripts.check_template import valid


def test_template_requires_blank_credentials():
    sample = "GEMINI_API_KEY=\nGROQ_API_KEY=\nJWT_SECRET=\nMONGODB_URI=\nSANDBOX_GITHUB_TOKEN="
    assert valid(sample)
    assert not valid(sample + "not-empty")
    assert not valid(sample + "\nOTHER_TOKEN=" + "not-empty")
    assert not valid(sample.replace("GROQ_API_KEY=", ""))
