from app.agent import save, stamp

FIELDS = (
    "Users",
    "Problem",
    "Current workflow",
    "Outcome",
    "Measure",
    "Requirement",
    "Acceptance",
    "Dependencies",
    "Risks",
    "Alternatives",
    "Edge cases",
    "Non-goals",
    "Performance",
)


def initialize(db, s, claims):
    fields = {"Problem": s["original"]}
    for k, value in s["decision"].get("proposed_fields", {}).items():
        if (
            k in FIELDS
            and k != "Problem"
            and value.strip()
            and any(value in claim for claim in claims)
        ):
            fields[k] = value
    ref = s["id"] + "-v1"
    doc = {
        "ref": ref,
        "fields": fields,
        "conflicts": {},
        "author": "agent",
        "at": stamp(),
        "context": claims[-3:],
        "previous": None,
    }
    db.put("prds", ref, doc, s["id"])
    s["version"] = ref
    s["missing"] = [f for f in FIELDS[:7] if f not in fields]


def draft(db, s, actor, field, value, *, resolve=False):
    if field not in FIELDS or not value.strip() or len(value) > 1200:
        raise ValueError("Choose a field and supply a value")
    if s["status"] not in {
        "discovery",
        "draft",
        "conflict",
        "pending",
        "in progress",
    } or s["decision"]["category"] not in {"feature", "enhancement"}:
        raise ValueError("Product discovery required")
    key = s["id"]
    versions = db.find("prds", parent=key)
    prev = versions[-1] if versions else {}
    fields = prev.get("fields", {"Problem": s["original"]})
    conflicts = prev.get("conflicts", {})
    if resolve:
        if field not in conflicts:
            raise ValueError("No active dispute")
        del conflicts[field]
        fields[field] = value
    elif field in fields and fields[field].casefold() != value.casefold():
        conflicts.setdefault(field, [fields[field]]).append(value)
    else:
        fields[field] = value
    ref = f"{key}-v{len(versions) + 1}"
    doc = {
        "ref": ref,
        "fields": fields,
        "conflicts": conflicts,
        "author": actor,
        "at": stamp(),
        "change": [field, value],
        "resolved": resolve,
        "previous": prev.get("ref"),
        "context": prev.get("context", []),
    }
    db.put("prds", ref, doc, key)
    s["version"] = ref
    s["missing"] = [f for f in FIELDS[:7] if f not in fields]
    save(
        db,
        s,
        "conflict" if conflicts else "draft" if s["missing"] else "pending",
        actor,
    )
    return s


def markdown(doc):
    fields = doc["fields"]
    lines = [
        f"# Product brief · {doc['ref']}",
        f"Revision by {doc['author']} at {doc['at']}",
    ]
    for f in FIELDS:
        lines.extend(["## " + f, fields.get(f, "Requires confirmation")])
    lines.extend(["## Discovery notes", *doc.get("context", [])])
    if "Alternatives" not in fields:
        lines.append(
            "Compare the proposed change with removing the manual step or configuring an existing feature. Which would meet the same outcome?"
        )
    if doc["conflicts"]:
        lines.append("## Blocked decisions")
        for k, choices in doc["conflicts"].items():
            lines.append(
                f"{k} has competing specifications. Confirm which to implement before defining tests. "
                + " | ".join(choices)
            )
    return "\n\n".join(lines)


def approve(db, s, actor, ref, comment, accept=True):
    if s["status"] != "pending" or s["version"] != ref or not comment.strip():
        raise ValueError("Stale or incomplete review")
    doc = db.find("prds", parent=s["id"], key=ref)[0]
    if actor in (s["owner"], doc["author"]):
        raise PermissionError()
    approval = {
        "reviewer": actor,
        "requester": s["owner"],
        "version": ref,
        "reason": comment,
        "at": stamp(),
        "accepted": accept,
    }
    db.put("approvals", ref, approval, s["id"])
    if accept:
        f = doc["fields"]
        ticket = {
            "id": ref,
            "title": f["Requirement"],
            "story": f"As {f['Users']}, I need {f['Requirement']} to achieve {f['Outcome']}.",
            "criteria": f["Acceptance"],
            "measure": f["Measure"],
            "dependencies": f.get("Dependencies", "Confirm in planning"),
            "done": "Verify acceptance and requester outcome",
            "status": "open",
            "priority": "untriaged",
        }
        db.put("tickets", ref, ticket, s["id"])
    save(db, s, "in progress" if accept else "discovery", actor)
    return s
