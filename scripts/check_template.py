"""Check the Git index, including partially staged files, without printing values."""

import subprocess
import sys


def valid(text: str) -> bool:
    required = {
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "JWT_SECRET",
        "MONGODB_URI",
        "SANDBOX_GITHUB_TOKEN",
    }
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not key.isidentifier() or not key.isupper():
            return False
        if (
            key.endswith(("_KEY", "_TOKEN", "_SECRET", "_PASSWORD", "_URI"))
            and value.strip()
        ):
            return False
        required.discard(key)
    return not required


if __name__ == "__main__":
    content = subprocess.check_output(["git", "show", ":.env.example"], text=True)
    if not valid(content):
        sys.exit("Invalid staged .env.example. Keep all credential placeholders empty.")
