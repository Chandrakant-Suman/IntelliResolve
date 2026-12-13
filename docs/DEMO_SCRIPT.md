# Recording guide • about seven minutes

Use synthetic data only. Before opening OBS Studio, follow the README, enable fixture mode and sign in to separate browser sessions as requester, PM, approver and engineer. Refresh after another role edits a case. Hide terminals with credentials. Capture the application window and microphone, then play back the result before sharing. No recording is included.

## 0:00–1:30 • Reconcile collections
Say “The dashboard and ledger disagree. I'll show what the agent can actually verify.” Submit “The collection dashboard is showing incorrect numbers.” Follow with “I expected 150 but saw 250.” Open Investigation. Compare T1 repeated twice, T2 paid and T3 pending. Point out that this is a reproduction in a synthetic service. As approver select the case and approve sandbox testing. Inspect the API return of 150 and validation results. Export the diff. This proposal is local.

## 1:30–3:15 • Challenge the proposed solution
Submit “We need AI to improve agent productivity.” Answer “Agents currently spend 10 minutes writing notes. Our target is 5 minutes.” In Requirements show the discovery notes. Explain that these numbers come from the example requester. Record the following as individual fields.

| Field | Stakeholder input |
|---|---|
| Users | Support agents |
| Current workflow | Write notes manually after each call |
| Outcome | Reduce time spent on notes without losing accuracy |
| Measure | Median note time from 10 to 5 minutes in a pilot |
| Requirement | Offer editable private notes |
| Acceptance | Agents can review and edit a note before saving it |
| Alternatives | Compare a reusable template with automated drafting |

## 3:15–4:15 • Preserve disagreement
As PM record a second Requirement, “Make notes public by default”. Show both versions, the conflict and the blocked approval. As PM resolve Requirement to “Private by default, share only after confirmation”. As an independent approver refresh, enter a reason and approve the current version. Show the local ticket and export the brief.

## 4:15–5:00 • Revise a classification
Submit “The system is not allowing agents to call customers after 7 PM. Please fix this.” Compare History with Investigation. The provisional bug changes after the API reports a cutoff that agrees with policy. No policy is edited.

## 5:00–6:00 • Handle failure
Submit “Report incorrect, shows 280 instead of 150.” Approve testing. Show the paid-only strategy retaining duplicate payments and the unique strategy failing the reversal check. Inspect escalation and the recommendation. The fixture source remains intact.

## 6:00–7:00 • Close the loop
As engineer use Deliver on the reviewed dashboard case with a verification note. As requester describe the outcome and choose Confirm, then Reopen with a counterexample. Show persisted history, Quality and the [CI runs](https://github.com/Chandrakant-Suman/IntelliResolve/actions). Explain classifier misses.

Optional unseen-input segment: submit “Customers are not receiving WhatsApp messages.” Answer “Since Monday, 2 customers say reminders never arrive.” Show the label move from bug to configuration, the 2 queued messages and the missing template_id in Investigation, and the recommendation that an admin changes it. Then try an interviewer's own wording and point at the matched cues and confidence in the decision reason.

If cloud services are unavailable, use local SQLite, empty provider settings and fixture mode. If the UI is unavailable, run the named tests in REQUIREMENTS_TRACEABILITY and show the real output. Explain that this is only a fallback.
