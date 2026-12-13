"""Record real agent runs as a Markdown transcript.

Runs the actual API and agent workflow against a throwaway SQLite database and
writes every exchange, decision, piece of evidence, fix attempt, approval and
status change to docs/AGENT_TRANSCRIPTS.md. Nothing in the output is written by
hand. Offline rules are used by default so the result is reproducible and
needs no API key; --live uses the free model configured in .env instead.

    python -m scripts.agent_transcripts            # offline rules
    python -m scripts.agent_transcripts --live     # configured free model
"""

import argparse
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.security import Login, create_user

OUT = Path(__file__).resolve().parent.parent / "docs" / "AGENT_TRANSCRIPTS.md"
ACCOUNTS = {
    "requester1": "requester",
    "requester2": "requester",
    "pm1": "pm",
    "approver1": "approver",
    "engineer1": "engineer",
    "admin1": "admin",
}


class Session:
    """Drive the API as different people and keep a Markdown log."""

    def __init__(self, client: TestClient):
        self.c = client
        self.tokens = {}
        for name, role in ACCOUNTS.items():
            # Throwaway credentials derived from the name; never printed.
            data = {"name": name, "password": name * 4}
            create_user(client.app.state.store, Login(**data), role)
            self.tokens[name] = client.post("/login", json=data).json()["token"]
        self.lines: list[str] = []
        self.seen_messages: set[str] = set()

    def _headers(self, who):
        return {"Authorization": "Bearer " + self.tokens[who]}

    def act(self, who, **body):
        r = self.c.post("/action", json=body, headers=self._headers(who))
        if r.status_code != 200:
            self.say(
                f"> **{who}** tried `{body['action']}` → refused ({r.status_code}): {r.json()['detail']}"
            )
            return None
        return r.json()

    def case(self, who, case_id):
        return self.c.get("/cases/" + case_id, headers=self._headers(who)).json()

    def say(self, *text):
        self.lines.extend(text)
        self.lines.append("")

    # ---- rendering -------------------------------------------------------

    def conversation(self, s, who="admin1"):
        detail = self.case(who, s["id"])
        for m in detail["messages"]:
            key = json.dumps(m, sort_keys=True)
            if key in self.seen_messages:
                continue
            self.seen_messages.add(key)
            speaker = (
                f"**Requester ({m['actor']})**"
                if m["actor"] == s["owner"]
                else "**Agent**"
            )
            self.say(f"{speaker}: {m['text']}")

    def decision(self, s):
        d = s.get("decision")
        if not d:
            return
        self.say(
            f"*Agent decision* · **{d['category']}** · confidence estimate "
            f"{d['confidence']} · tool `{d['tool']}` · status **{s['status']}** · "
            f"mode {s.get('mode', '')}",
            f"> {d['reason']}",
        )

    def history(self, s):
        rows = ["| # | Category | Source | Reason |", "|---|---|---|---|"]
        for i, h in enumerate(s["history"], 1):
            reason = h["reason"].replace("|", "/")[:140]
            rows.append(f"| {i} | {h['category']} | {h.get('source', '')} | {reason} |")
        self.say("**Classification history (never overwritten)**", *rows)

    def evidence(self, s, who="admin1"):
        for e in self.case(who, s["id"])["evidence"]:
            self.say(
                f"**Evidence** ({e['scope']}, sandbox revision `{e['fixture_revision'][:7]}`)"
            )
            facts = [
                f"- Finding: {e.get('finding', 'none')}",
                f"- API response: `{json.dumps(e['api'])}`",
            ]
            if "rows" in e:
                facts.append(f"- Database rows: `{json.dumps(e['rows'])}`")
            if "expected" in e:
                facts.append(
                    f"- Independent check (distinct paid SQL): expected **{e['expected']}**, service returned **{e['actual']}**"
                )
            if "configuration" in e:
                facts.append(
                    f"- Configuration read: `{json.dumps(e['configuration'])}`"
                )
            if "hour" in e:
                facts.append(f"- Hour checked: {e['hour']}:00")
            facts.append(f"- Service log: `{e['log']}`")
            if e.get("recommendation"):
                facts.append(f"- Recommendation: {e['recommendation']}")
            if e.get("escalation"):
                facts.append(f"- Escalation: {e['escalation']}")
            self.say(*facts)
            if e.get("proposal"):
                p = e["proposal"]
                self.say(
                    f"**Proposed fix** (generated by {p['generator']}; hypothesis: {p['hypothesis']})",
                    "```diff",
                    p["diff"].rstrip(),
                    "```",
                )

    def validation(self, s):
        if "validation" not in s:
            return
        rows = ["| Attempt | Generator | Hypothesis | Result |", "|---|---|---|---|"]
        for a in s["validation"]:
            rows.append(
                f"| {a['attempt']} | {a['generator']} | {a['hypothesis']} | "
                f"{'PASS' if a['passed'] else 'FAIL'}: {a['reason']} |"
            )
        self.say("**Isolated test attempts**", *rows)
        for a in s["validation"][1:]:
            self.say(
                f"Attempt {a['attempt']} diff:", "```diff", a["diff"].rstrip(), "```"
            )
        failing = [r for a in s["validation"] for r in a["results"] if not r["passed"]]
        if failing:
            label = (
                "Trusted cases that failed attempts broke: "
                if s["validation"][-1]["passed"]
                else "Failing trusted cases: "
            )
            self.say(
                label
                + "; ".join(
                    f"`{r['name']}` expected {r['expected']}, got {r['actual']}"
                    for r in failing
                )
            )
        self.say(f"*Hand-off:* {s['handoff']}")
        if s.get("escalation"):
            esc = s["escalation"]
            self.say(
                "**Escalation report**",
                f"- Problem: {esc['problem']}",
                f"- Expected {esc['expected']}, actual {esc['actual']}",
                f"- Hypotheses tried: {'; '.join(esc['hypotheses'])}",
                f"- Attempts: {esc['attempts']}",
                f"- Next step: {esc['next_step']}",
            )

    def transitions(self, s):
        path = " → ".join([s["transitions"][0][0]] + [t[1] for t in s["transitions"]])
        self.say(f"*Status path:* {path}")


def requirements(t: Session, s):
    docs = t.case("admin1", s["id"])["documents"]
    t.say(
        f"**Requirements document** ({len(docs)} version(s)). Latest version:",
        "<details><summary>Show the full generated PRD</summary>",
        "",
        docs[-1].replace("\n## ", "\n##### ").replace("# Product", "#### Product", 1),
        "",
        "</details>",
    )


def run(live: bool) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        options = {
            "sqlite_path": Path(tmp) / "transcripts.db",
            "database": "sqlite",
            "app_env": "test",
            "sandbox_mode": "fixture",
        }
        cfg = Settings(**options) if live else Settings(_env_file=None, **options)
        with TestClient(create_app(cfg)) as client:
            t = Session(client)
            body = scenarios(t)
            client.app.state.store.close()
    mode = "configured free model" if live else "offline rules (no model key)"
    head = [
        "# Agent transcripts",
        "",
        f"Generated {datetime.now(UTC):%d %B %Y %H:%M} UTC by `python -m scripts.agent_transcripts"
        + (" --live" if live else "")
        + f"` from actual execution. Decision mode: **{mode}**. Every message, decision, "
        "piece of evidence, generated diff and test result below was produced by the running "
        "system against a throwaway database and the synthetic sandbox. Nothing was edited by "
        "hand. Accounts are synthetic and their credentials are not recorded.",
        "",
        (
            "Who does what: the **triage agent** (app/agent.py, app/rules.py) understands the "
            "request, asks for missing facts and classifies it; the **engineering agent** "
            "(app/engineering.py, app/repair.py) investigates the sandbox and generates and tests "
            "fixes; the **product agent** (app/product.py) drafts and versions requirements; the "
            "**ownership agent** (app/ownership.py) tracks delivery, confirmation and reopening. "
            "People approve every gate."
        ),
        "",
    ]
    text = "\n".join(head + body)
    return "\n".join(line.rstrip() for line in text.splitlines()).rstrip() + "\n"


def scenarios(t: Session) -> list[str]:
    # 1 -------------------------------------------------------------------
    t.say(
        "## Scenario 1 · Ambiguous bug",
        "Requester types: *The collection dashboard is showing incorrect numbers.*",
    )
    s = t.act(
        "requester1",
        action="message",
        text="The collection dashboard is showing incorrect numbers.",
    )
    t.conversation(s)
    t.decision(s)
    s = t.act(
        "requester1", action="message", case=s["id"], text="I expected 150 but saw 250."
    )
    t.conversation(s)
    t.decision(s)
    t.evidence(s)
    t.say("The requester cannot approve their own fix:")
    t.act("requester1", action="test", case=s["id"], ref=s["evidence"][-1])
    t.say("**approver1** approves isolated testing of the generated fix.")
    s = t.act("approver1", action="test", case=s["id"], ref=s["evidence"][-1])
    t.validation(s)
    t.say("**engineer1** records delivery; the requester then confirms the outcome.")
    s = t.act(
        "engineer1",
        action="deliver",
        case=s["id"],
        text="Deduplicated totals verified against the ledger.",
    )
    s = t.act(
        "requester1", action="confirm", case=s["id"], text="Dashboard now shows 150."
    )
    t.transitions(s)

    # 2 + 4 ---------------------------------------------------------------
    t.say(
        "## Scenario 2 · Ambiguous requirement",
        "Requester types: *We need AI to improve agent productivity.*",
    )
    p = t.act(
        "requester2", action="message", text="We need AI to improve agent productivity."
    )
    t.conversation(p)
    t.decision(p)
    p = t.act(
        "requester2",
        action="message",
        case=p["id"],
        text="Agents currently spend 10 minutes writing notes after each call. We want that down to 5 minutes.",
    )
    t.conversation(p)
    t.decision(p)
    requirements(t, p)

    # 3 -------------------------------------------------------------------
    t.say(
        "## Scenario 3 · Incorrect initial classification",
        "Requester types: *The system is not allowing agents to call customers after 7 PM. Please fix this.*",
    )
    c = t.act(
        "requester1",
        action="message",
        text="The system is not allowing agents to call customers after 7 PM. Please fix this.",
    )
    t.conversation(c)
    t.decision(c)
    t.evidence(c)
    t.history(c)
    t.transitions(c)

    t.say(
        "## Scenario 4 · Conflicting stakeholders",
        "Two people add contradicting requirements in their own words.",
    )
    p = t.act(
        "pm1",
        action="statement",
        case=p["id"],
        ref=p["version"],
        text="Notes must stay private to the agent by default.",
    )
    t.say(
        f"**pm1**: Notes must stay private to the agent by default. → status **{p['status']}**"
    )
    p = t.act(
        "approver1",
        action="statement",
        case=p["id"],
        ref=p["version"],
        text="Notes must be public to the whole team by default.",
    )
    t.say(
        f"**approver1**: Notes must be public to the whole team by default. → status **{p['status']}**"
    )
    t.say("Approval is attempted while the conflict is open:")
    t.act(
        "approver1", action="approve", case=p["id"], ref=p["version"], text="Looks fine"
    )
    t.say("The engineer is not allowed to resolve the conflict:")
    t.act(
        "engineer1",
        action="resolve",
        case=p["id"],
        ref=p["version"],
        text="Make them public.",
    )
    p = t.act(
        "pm1",
        action="resolve",
        case=p["id"],
        ref=p["version"],
        text="Private by default; an agent can share a note after confirming.",
    )
    t.say(
        f"**pm1** resolves: Private by default; an agent can share a note after confirming. → status **{p['status']}**"
    )
    p = t.act(
        "approver1",
        action="approve",
        case=p["id"],
        ref=p["version"],
        text="Agreed with the resolution and metrics.",
    )
    t.say(f"**approver1** approves the current version → status **{p['status']}**")
    detail = t.case("admin1", p["id"])
    for ticket in detail["tickets"]:
        t.say(
            f"**Ticket** `{ticket['id'].rsplit('-', 1)[-1]}` · {ticket['title']} · {ticket['status']}",
            f"- Story: {ticket['story']}",
            "- Acceptance criteria:",
            ticket["criteria"],
            "- Success metrics:",
            ticket["measure"],
        )
    requirements(t, p)
    t.transitions(p)

    # 5 -------------------------------------------------------------------
    t.say(
        "## Scenario 5 · Failed autonomous resolution",
        "Requester types: *Report incorrect, shows 280 instead of 150.*",
    )
    r = t.act(
        "requester2",
        action="message",
        text="Report incorrect, shows 280 instead of 150.",
    )
    t.conversation(r)
    t.decision(r)
    t.evidence(r)
    t.say("**approver1** approves isolated testing.")
    r = t.act("approver1", action="test", case=r["id"], ref=r["evidence"][-1])
    t.validation(r)
    t.transitions(r)
    t.say(
        "### Recovery after a person documents the business rule",
        "**admin1** adds knowledge: *A reversal cancels the original paid transaction.*",
    )
    t.act(
        "admin1",
        action="publish",
        field="Finance rule: reversals",
        text="A reversal cancels the original paid transaction.",
    )
    r2 = t.act(
        "requester2",
        action="message",
        text="Report still incorrect, shows 280 instead of 150.",
    )
    t.conversation(r2)
    t.decision(r2)
    t.say("**approver1** approves isolated testing again.")
    r2 = t.act("approver1", action="test", case=r2["id"], ref=r2["evidence"][-1])
    t.validation(r2)
    t.transitions(r2)

    # Unseen inputs -------------------------------------------------------
    t.say("## Additional unseen inputs")
    for who, text, reply in [
        (
            "requester1",
            "Customers are not receiving WhatsApp messages.",
            "Since Monday, 2 customers say reminders never arrive.",
        ),
        ("requester2", "Agents cannot call customers after 6 PM.", None),
        ("requester1", "The dialer is very slow.", None),
    ]:
        t.say(f"### {text}")
        u = t.act(who, action="message", text=text)
        if reply and u["status"] == "gathering":
            u = t.act(who, action="message", case=u["id"], text=reply)
        t.conversation(u)
        t.decision(u)
        t.evidence(u)
        if len(u["history"]) > 1:
            t.history(u)
        t.transitions(u)
    return t.lines


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--live", action="store_true", help="use the free model configured in .env"
    )
    OUT.write_text(run(parser.parse_args().live), encoding="utf8")
    print(f"Wrote {OUT}")
