"""Explainable offline triage used when no free model is configured.

Each category has weighted cue phrases. A cue ending in "*" matches any word with
that prefix. The latest message counts twice, so new evidence can revise an earlier
label. Scores become a margin-based confidence that is not calibrated.
"""

import re

CUES: dict[str, dict[str, float]] = {
    "duplicate": {
        "duplicate of": 4,
        "duplicate": 3,
        "same as": 4,
        "same issue": 4,
        "same problem": 4,
        "same * problem": 3,
        "already report*": 4,
        "already track*": 4,
        "already raised": 4,
        "already logged": 4,
        "already asked": 4,
        "already open*": 4,
        "another ticket": 4,
        "raised again": 3,
        "raising again": 3,
        "repeated": 3,
        "we logged": 2,
        "raised last": 2,
        "ticket #": 1,
    },
    "configuration": {
        "permission*": 3,
        "access": 2,
        "role": 2,
        "setting*": 3,
        "configur*": 3,
        "config": 3,
        "disabled": 3,
        "enabled": 2,
        "quota": 3,
        "limit": 2,
        "expired": 3,
        "api key": 3,
        "credential*": 3,
        "licen*": 2,
        "timezone": 3,
        "time zone": 3,
        "business hours": 2,
        "window": 2,
        "set wrong": 3,
        "set to": 2,
        "can't see": 2,
        "cannot see": 2,
        "cannot access": 2,
        "lost access": 3,
        "account": 1,
    },
    "bug": {
        "incorrect": 2,
        "wrong": 2,
        "broken": 3,
        "bug": 3,
        "fail*": 2,
        "error*": 2,
        "crash*": 3,
        "exception": 3,
        "mismatch*": 2,
        "not matching": 2,
        "doesn't match": 2,
        "does not match": 2,
        "disappear*": 3,
        "blank": 2,
        "missing": 1,
        "never": 2,
        "stuck": 2,
        "spinning": 2,
        "drops": 2,
        "twice": 2,
        "throws": 2,
        "not working": 3,
        "stopped": 2,
        "not receiving": 2,
        "not allowing": 2,
        "blocked": 1,
        "cannot": 1,
        "fix": 1,
        "since": 1,
    },
    "feature": {
        "add": 2,
        "new": 1,
        "introduce": 2,
        "build": 2,
        "create": 2,
        "support": 2,
        "need": 1,
        "want": 1,
        "would like": 2,
        "a way to": 2,
        "option to": 2,
        "ability to": 2,
        "could we get": 2,
        "would be great": 2,
        "have an": 1,
        "export": 1,
        "download": 1,
        "dashboard for": 2,
        "builder": 1,
    },
    "enhancement": {
        "improv*": 3,
        "enhanc*": 3,
        "faster": 3,
        "quicker": 3,
        "slow*": 2,
        "latency": 3,
        "reduce": 2,
        "simplif*": 3,
        "better": 2,
        "bigger": 2,
        "smaller": 2,
        "too long": 2,
        "existing": 2,
        "productivity": 2,
        "should also": 2,
        "also let": 2,
        "partial": 1,
        "next to": 1,
    },
}

# A leading verb that asks to change something that already exists.
REFINE = re.compile(r"^\s*(make|let|allow|show|sort|rename|move)\b", re.IGNORECASE)


def _pattern(cue: str) -> re.Pattern:
    parts = []
    for word in cue.split():
        if word == "*":
            parts.append(r"\w+")
        elif word.endswith("*"):
            parts.append(re.escape(word[:-1]) + r"\w*")
        else:
            parts.append(re.escape(word))
    return re.compile(r"(?<!\w)" + r"\s+".join(parts) + r"(?!\w)", re.IGNORECASE)


PATTERNS = {
    label: [(cue, _pattern(cue), weight) for cue, weight in cues.items()]
    for label, cues in CUES.items()
}


def score(text: str) -> tuple[dict[str, float], dict[str, list[str]]]:
    lines = [line for line in text.splitlines() if line.strip()] or [""]
    totals = dict.fromkeys(CUES, 0.0)
    matched: dict[str, list[str]] = {label: [] for label in CUES}
    for index, line in enumerate(lines):
        factor = 2.0 if index == len(lines) - 1 and len(lines) > 1 else 1.0
        normalized = line.replace("’", "'")
        for label, patterns in PATTERNS.items():
            for cue, pattern, weight in patterns:
                if pattern.search(normalized):
                    totals[label] += weight * factor
                    matched[label].append(cue.replace("*", ""))
        if REFINE.match(normalized):
            totals["enhancement"] += 2 * factor
            matched["enhancement"].append("refine verb")
    return totals, matched


def classify(text: str) -> tuple[str, float, list[str], list[str]]:
    """Return category, confidence, matched cues and plausible alternatives."""
    totals, matched = score(text)
    ranked = sorted(totals, key=lambda k: totals[k], reverse=True)
    top, second = ranked[0], ranked[1]
    if totals[top] == 0:
        return "bug", 0.3, [], []
    margin = (totals[top] - totals[second]) / (totals[top] + totals[second])
    confidence = round(min(0.85, 0.4 + 0.45 * margin), 2)
    alternatives = [k for k in ranked[1:] if totals[k] > 0][:2]
    return top, confidence, sorted(set(matched[top])), alternatives
