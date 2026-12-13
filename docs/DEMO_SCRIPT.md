# Recording guide • about seven minutes

Use synthetic data only. Before opening OBS Studio, follow the README, enable fixture mode and sign in to separate browser sessions as requester, PM, approver and engineer. Refresh after another role edits a case. Hide terminals with credentials. Capture the application window and microphone, then play back the result before sharing. No recording is included.

## 0:00–1:30 • Reconcile collections
Say “The dashboard and ledger disagree. I'll show what the agent can actually verify.” Submit “The collection dashboard is showing incorrect numbers.” Follow with “I expected 150 but saw 250.” Open Investigation. Compare T1 repeated twice, T2 paid and T3 pending. Point out that this is a reproduction in a synthetic service. Open Investigation and read the generated diff for collections_total and its hypothesis. As approver choose Approve isolated testing. Show attempt 1 passing the reported reproduction and every trusted case, then export the diff. Nothing changed in the source; publication to the sandbox is a separate admin action.

## 1:30–3:15 • Challenge the proposed solution
Submit “We need AI to improve agent productivity.” The agent asks how productivity is measured. Answer in your own words, for example “Agents currently spend 10 minutes writing notes after each call. We want that down to 5 minutes.” Open Requirements. Point out that the agent drafted every section itself: stated items quote the requester by name, everything else is marked as an agent proposal. Show that “AI” appears as the requested solution under Alternatives, next to cheaper options, and that the open questions ask whether the technology is necessary. Show the derived metric “from 10 to 5 minutes” and its Given/When/Then criterion, both built only from the stated numbers.

## 3:15–4:15 • Preserve disagreement
Signed in as PM, type “Notes must stay private to the agent by default.” and choose Add to requirements. Signed in as a second stakeholder, type “Notes must be public to the whole team by default.” Show the Blocked decisions section quoting both people and the disabled approval. As PM type “Private by default; an agent can share a note after confirming.” and choose Record as resolution. As an independent approver, write a review comment and approve the current version. Show the Resolved decisions section, the agreed items, the generated ticket and the Markdown export.

## 4:15–5:00 • Revise a classification
Submit “The system is not allowing agents to call customers after 7 PM. Please fix this.” Compare History with Investigation. The provisional bug changes after the API reports a cutoff that agrees with policy. No policy is edited.

## 5:00–6:00 • Handle failure
Submit “Report incorrect, shows 280 instead of 150.” Show the generated diff for report_total in Investigation. As approver choose Approve isolated testing. Attempt 1 removes duplicates and pending rows but fails the trusted “reversed payment” case. The agent escalates and asks for the reversal rule instead of guessing. As admin add Knowledge “A reversal cancels the original paid transaction.” Submit the report again and approve testing: attempt 1 fails as before, attempt 2 adds reversal netting and passes. Point out that every failed candidate was discarded and the original source never changed.

## 6:00–7:00 • Close the loop
As engineer use Deliver on the reviewed dashboard case with a verification note. As requester describe the outcome and choose Confirm, then Reopen with a counterexample. Show persisted history, Quality and the [CI runs](https://github.com/Chandrakant-Suman/IntelliResolve/actions). Explain classifier misses.

Optional unseen-input segment: submit “Customers are not receiving WhatsApp messages.” Answer “Since Monday, 2 customers say reminders never arrive.” Show the label move from bug to configuration, the 2 queued messages and the missing template_id in Investigation, and the recommendation that an admin changes it. Then try an interviewer's own wording and point at the matched cues and confidence in the decision reason.

If cloud services are unavailable, use local SQLite, empty provider settings and fixture mode. If the UI is unavailable, run the named tests in REQUIREMENTS_TRACEABILITY and show the real output. Explain that this is only a fallback.
