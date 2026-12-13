import json
import os
from pathlib import Path

import httpx
import streamlit as st
from design import BRAND, sign_in, styles
from dotenv import dotenv_values

url = (
    os.getenv("API_URL")
    or dotenv_values(".env").get("API_URL")
    or "http://127.0.0.1:8000"
).rstrip("/")
st.set_page_config(
    page_title="IntelliResolve", layout="wide", page_icon=":material/layers:"
)
styles()
state = st.session_state


def api(path, body=None):
    try:
        r = httpx.request(
            "GET" if body is None else "POST",
            url + path,
            json=body,
            headers={"Authorization": "Bearer " + state.token}
            if "token" in state
            else {},
            timeout=100,
        )
        if r.status_code == 401:
            state.clear()
        if r.is_error:
            st.error(
                r.json().get(
                    "detail", "Service unavailable. Check storage and refresh."
                )
            )
            st.stop()
        return r.json()
    except (ValueError, httpx.HTTPError):
        st.error(
            "Cannot reach IntelliResolve. Check the API and refresh before retrying."
        )
        st.stop()


WORKING = {
    "message": "The agent is reading your request, checking knowledge and deciding the next step. A live model can take up to 20 seconds…",
    "test": "Generating and testing fixes in an isolated process…",
    "statement": "Updating the requirements…",
    "resolve": "Recording the resolution…",
}


def act(action, case="", **kwargs):
    with st.spinner(WORKING.get(action, "Working…"), show_time=True):
        response = api("/action", {"action": action, "case": case, **kwargs})
    if "id" in response:
        state.next_case = response["id"]
    st.rerun()


if "token" not in state:
    sign_in(api)
    st.stop()

data = api("/workspace")
role = data["role"]
cases = {s["id"]: s for s in data["cases"]}
with st.sidebar:
    st.html(BRAND)
    if st.button("New request", type="primary", icon=":material/add:", width="stretch"):
        state.current = ""
        state.picker = ""
        st.rerun()
    if "next_case" in state:
        state.picker = state.current = state.pop("next_case")
    options = [""] + list(cases)
    current = state.get("current", "")
    case = st.selectbox(
        "Request",
        options,
        index=options.index(current) if current in options else 0,
        format_func=lambda i: (
            cases[i]["original"][:55] if i else "Start a conversation"
        ),
        key="picker",
    )
    if st.button("Refresh", icon=":material/refresh:", width="stretch"):
        st.rerun()
    st.divider()
    st.text(data["name"])
    st.caption(role.title() + " · Sandbox " + data["sandbox"])
    if st.button("Sign out", icon=":material/logout:", width="stretch"):
        api("/logout", {})
        state.clear()
        st.rerun()
st.title("Workspace overview")
metrics = st.container(key="metrics")
for col, (title, status) in zip(
    metrics.columns(5),
    [
        ("Requests", None),
        ("Pending review", ["pending", "awaiting approval"]),
        ("Blocked", ["blocked", "conflict"]),
        ("Escalated", ["escalated"]),
        ("Closed", ["closed"]),
    ],
    strict=True,
):
    col.metric(
        title, sum(1 for s in cases.values() if not status or s["status"] in status)
    )
chat, eng, product, tracker, knowledge, audit, quality = st.tabs(
    [
        "Conversation",
        "Investigation",
        "Requirements",
        "Tracker",
        "Knowledge",
        "History",
        "Quality",
    ]
)
with tracker:
    status = st.selectbox(
        "Filter by status", ["All"] + sorted({s["status"] for s in cases.values()})
    )
    st.dataframe(
        [
            {k: s[k] for k in ("original", "owner", "status", "updated")}
            for s in cases.values()
            if status in ("All", s["status"])
        ]
    )
    if role in ("pm", "engineer", "admin") and st.button(
        "Refresh reminders and GitHub status"
    ):
        act("sync")
with quality:
    live = Path(__file__).resolve().parents[1] / "artifacts" / "live.json"
    if live.exists():
        sample = json.loads(live.read_text(encoding="utf8"))
        st.subheader("Live provider smoke test")
        st.caption(
            f"{sample['correct']} correct across {sample['attempted']} attempts · {sample['planned']} planned. Synthetic examples only."
        )
        st.dataframe(sample["cases"], hide_index=True)
        st.divider()
    path = Path(__file__).resolve().parents[1] / "evaluation" / "results.json"
    if path.exists():
        full = json.loads(path.read_text())
        st.subheader("Classification quality")
        st.caption(
            "Offline rules · Synthetic requests · The development set was used for "
            "tuning and the held-out set was written by the same author, so both "
            "overstate accuracy on unseen requests."
        )
        for dataset in ("development", "holdout"):
            report = full[dataset]
            st.markdown(f"**{dataset.title()} set**")
            for col, (label, value) in zip(
                st.columns(3),
                [
                    ("Examples", report["n"]),
                    ("Accuracy", f"{report['accuracy']:.0%}"),
                    ("Macro F1", f"{report['macro_f1']:.3f}"),
                ],
                strict=True,
            ):
                col.metric(label, value)
        st.dataframe(
            [
                {
                    "Category": key.title(),
                    **{k.title(): round(v, 3) for k, v in row.items()},
                }
                for key, row in full["holdout"]["metrics"].items()
            ],
            hide_index=True,
        )
        with st.expander("Full evaluation report"):
            st.json(full)
    else:
        st.info("No evaluation report on this host.")
with knowledge:
    query = st.text_input("Find documentation")
    for item in data["knowledge"]:
        if query.lower() in item["text"].lower():
            st.write(item["source"], item["version"])
            st.text(item["text"])
    if role == "admin":
        source = st.text_input("Source name")
        content = st.text_area("New version")
        if st.button("Publish to all users"):
            act("publish", field=source, text=content)
if not case:
    with chat:
        st.html(
            '<div class="ir-empty"><h2>What can we help resolve?</h2><p>Type in the box at the bottom of the screen, in your own words. Include what you expected and what happened.</p></div>'
        )
    # Outside the tab, Streamlit pins the box to the bottom of the screen.
    if text := st.chat_input("Describe the problem or outcome you need"):
        act("message", text=text)
    st.stop()
s = cases[case]
details = api("/cases/" + case)
ref = s.get("version", "")
with chat:
    st.subheader(s["status"].title())
    st.caption(s.get("mode", "") + " · " + case[:8])
    for m in details["messages"]:
        with st.chat_message("user" if m["actor"] == s["owner"] else "assistant"):
            st.text(m["text"])
    if s.get("error"):
        st.error(s["error"])
    if "decision" in s:
        d = s["decision"]
        st.write(d["category"], " · estimate", d["confidence"])
        st.text(d["reason"])
    if s.get("sources") or s.get("duplicates"):
        with st.expander("Related sources and possible duplicates"):
            st.json({k: s.get(k) for k in ("sources", "duplicates")})
REPLY_STATES = {
    "gathering",
    "review",
    "deferred",
    "escalated",
    "discovery",
    "reopened",
    "classified",
    "draft",
    "pending",
    "conflict",
    "in progress",
}
if s["owner"] == data["name"] and s["status"] in REPLY_STATES:
    # Pinned to the bottom of the screen so the requester can always reply.
    if reply := st.chat_input("Reply or add context in your own words"):
        act("message", case, text=reply)
elif s["owner"] == data["name"]:
    st.caption(f"Replies are paused while this request is {s['status']}.")
with eng:
    for index, e in enumerate(details["evidence"]):
        st.write(e["scope"])
        st.text(e["finding"])
        with st.expander("View investigation evidence"):
            st.json(e)
        if e.get("escalation"):
            st.warning(e["escalation"])
        if e.get("proposal"):
            st.caption(
                f"Proposed fix · {e['proposal']['generator']} · "
                f"{e['proposal']['hypothesis']}"
            )
            st.code(e["proposal"]["diff"], language="diff")
    if (
        s["status"] == "awaiting approval"
        and role in ("admin", "approver")
        and st.button("Approve isolated testing of generated fixes")
    ):
        act("test", case, ref=s["evidence"][-1])
    if "validation" in s:
        st.text(s["handoff"])
        for attempt in s["validation"]:
            icon = "✅" if attempt["passed"] else "❌"
            with st.expander(
                f"{icon} Attempt {attempt['attempt']} · {attempt['generator']} · "
                f"{attempt['reason']}"
            ):
                st.write(attempt["hypothesis"])
                if attempt["diff"]:
                    st.code(attempt["diff"], language="diff")
                    st.download_button(
                        "Export diff",
                        attempt["diff"],
                        file_name=f"attempt-{attempt['attempt']}.diff",
                        key=f"diff-{attempt['attempt']}",
                    )
                st.dataframe(attempt["results"], hide_index=True)
        if s.get("escalation"):
            st.error(s["escalation"]["next_step"])
            st.json(s["escalation"])
        if (
            data["destination"]
            and s["status"] == "review"
            and s["validation"][-1]["passed"]
            and st.button("Publish draft PR to " + data["destination"])
        ):
            act("pull", case, ref=s["tested_ref"], field=data["destination"])
with product:
    if details["documents"]:
        document = st.selectbox(
            "Version",
            details["documents"][::-1],
            format_func=lambda doc: doc.splitlines()[0],
        )
        st.markdown(document)
        st.download_button("Export Markdown", document, file_name="brief.md")
        for ticket in details["tickets"]:
            with st.expander(f"Ticket · {ticket['title']} · {ticket['status']}"):
                st.json(ticket)
                if (
                    data["destination"]
                    and s["status"] == "in progress"
                    and ticket["status"] == "open"
                    and st.button(
                        "Publish to " + data["destination"], key="pub-" + ticket["id"]
                    )
                ):
                    act("issue", case, ref=ticket["id"], field=data["destination"])
    if s["status"] in ("discovery", "pending", "draft", "conflict", "in progress"):
        if s.get("missing"):
            st.warning("A person still needs to state: " + ", ".join(s["missing"]))
        st.caption(
            "Write in your own words. The agent sorts each sentence into the "
            "requirements, quotes it with your name, and flags contradictions "
            "with other stakeholders instead of overwriting them."
        )
        value = st.text_area("Stakeholder input, decision or review comment")
        if st.button("Add to requirements"):
            act("statement", case, ref=ref, text=value)
        if (
            s["status"] == "conflict"
            and role in ("admin", "pm", "approver")
            and st.button("Record as resolution of the open conflict")
        ):
            act("resolve", case, ref=ref, text=value)
        if (
            s["status"] == "pending"
            and role in ("admin", "approver")
            and document == details["documents"][-1]
        ):
            if st.button("Approve current version and create local ticket"):
                act("approve", case, ref=ref, text=value)
            if st.button("Request changes"):
                act("reject", case, ref=ref, text=value)
with tracker:
    for remote in details["remote"]:
        st.link_button(
            f"GitHub · {remote['state']}" + (" · draft" if remote["draft"] else ""),
            remote["url"],
        )
        st.caption("Last checked " + remote["checked"])
    st.json(details["tasks"])
    note = st.text_area("Evidence or blocker")
    for action in {
        "review": ["deliver"],
        "in progress": ["deliver", "block"],
        "blocked": ["resume"],
        "validation": ["confirm", "reopen"],
        "closed": ["reopen"],
        "escalated": ["deliver"],
        "reopened": ["deliver"],
    }.get(s["status"], []):
        if st.button(action.title()):
            act(action, case, text=note)
    st.json(details["feedback"])
with audit:
    st.json(s["history"])
    st.json(s["transitions"])
    st.json(details["approvals"])
    if "audit" in details:
        st.json(details["audit"])
