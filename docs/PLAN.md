The first release should let a requester describe a problem, see what evidence changed the decision and confirm whether the solution worked. Use the [repository](https://github.com/Chandrakant-Suman/IntelliResolve) for source and verification records.

## Delivery sequence

1. Start the API and UI locally. Check persistence, redacted logs, provider limits and continuous integration.

2. Ask follow-up questions only when the answer could change the next action. Save each classification and its rationale.

3. Reproduce defects in a sandbox and test proposed changes against trusted cases.

4. Preserve product decisions across revisions and require approval before creating tickets.

5. Retrieve prior resolutions and schedule follow-ups until the requester confirms the outcome.

6. Check permissions at every action and expose the approval queue in the UI.

7. Evaluate decisions and recovery using repeatable tests. Separate live model runs from offline checks.

8. Verify the deployed revision, rehearse the demonstration and record unresolved gaps.

## Demonstration checklist

- [ ] Compare dashboard totals against underlying records.

- [ ] Turn a vague productivity goal into measurable requirements.

- [ ] Check the calling policy before treating the 7 PM restriction as a defect.

- [ ] Preserve conflicting stakeholder requests until a decision is recorded.

- [ ] Show a failed fix, the test evidence and the handoff to engineering.

## Release checks

Run tests, formatting and secret checks for each module. Confirm the remote commit and its CI result before recording success. Keep external services disabled unless free access is confirmed. Record the video from a working build.
