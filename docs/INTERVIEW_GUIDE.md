# Interview rehearsal

## Agent decisions
1. **What makes a turn agentic?** A decision can request evidence, trigger a local service, revise a label and pause for review.
2. **Why LangGraph?** The graph separates deciding, saving and conditional inspection in one process.
3. **What persists?** Store records messages, decisions, questions, transitions, evidence references and ownership.
4. **How is context limited?** The model sees six recent messages, a summary, original claim and up to three retrieved sources.
5. **What guides questions?** Model mode requests missing evidence. Offline rules inspect the wording and presence of concrete examples.
6. **What prevents loops?** A repeated question or the configured clarification limit leads to escalation.
7. **How are outputs validated?** Decision constrains categories, scores, fields and tool choices using Pydantic.
8. **Why retain earlier classifications?** A reviewer can compare the initial bug hypothesis to the later dialer finding.
9. **Is confidence calibrated?** No. Offline confidence is 0.4 plus 0.45 times the score margin between the top two categories (0.3 with no cue). It ranks certainty but is not a probability. The model estimate is also uncalibrated.
10. **How does the service recover from model failure?** It saves a deferred state and allows the owner to try again.

## Engineering and product
11. **What is reproduced?** The synthetic ledger returns 250 paid against 150 after deduplication.
12. **What independent check exists?** A distinct-transaction SQL query provides the comparison.
13. **How is a fix produced?** app/repair.py asks the configured model for a replacement function, or runs an offline search that rewrites the defective function's syntax tree from hypotheses (repeated IDs, non-paid rows, reversals) found in evidence and failing tests.
14. **How is generated code contained?** A static check allows one function with the same signature and no imports, dunder names or dangerous builtins. It then runs in a separate `python -I -S` process with an empty environment, a temporary directory, a timeout and only pure builtins (plus memory and CPU limits on Linux). This is not an OS sandbox, which the documentation states.
15. **What invalidates a candidate?** An API mismatch or failed trusted example prevents success.
16. **Why does the report escalate?** The first candidate fails the trusted reversed-payment case. No knowledge defines how reversals behave, so the agent asks instead of inventing a rule. After an admin documents the rule, the second attempt nets out reversals and passes.
17. **Can it change calling policy?** No. The tool reads the hour from the claim ("after 7 PM" → 19:00), calls the read-only sandbox endpoint for that hour and compares the configured cutoff with policy. A claim at 18:00 is not reproduced and stays an unconfirmed bug.
18. **How does a PRD start?** Once the users, workflow or goal are known (or questions run out), app/product.py drafts every section from the conversation. Sentences are quoted verbatim as stated items with the author. Stories, Given/When/Then criteria, derived metrics, alternatives, risks, edge cases and open questions are agent proposals until an approver accepts the version. A model may add items, but any stated item without an exact quote is downgraded to a proposal.
19. **How are contradictory statements handled?** A statement that contradicts another person's stated or agreed item in the same section opens a conflict. Both statements are kept, approval is blocked, and only a PM, approver or admin can record a free-text resolution. The resolution, both originals and who decided are kept in the next version.
20. **How do tickets stay unique?** The approved document reference is the storage key.

## Knowledge and ownership
21. **What is RAG here?** Relevant scoped documents are included as untrusted context in a model turn.
22. **Why embeddings?** They can associate related terms with little word overlap.
23. **What does FAISS rank?** Inner products of normalized MiniLM vectors. The index is rebuilt per query.
24. **What if loading fails?** Supported load failures fall back to token overlap.
25. **What happens to superseded sources?** Retrieval keeps the latest document per scope and source.
26. **How are duplicates flagged?** A Jaccard score of 0.6 or higher yields same-owner candidates for review.
27. **Does feedback train weights?** No. Confirmations and reopen notes update retrieval records.
28. **How do reminders work?** Startup and a 30-minute job check for day-old open cases.
29. **Who confirms success?** The original owner after delivery with supporting notes.
30. **Can work reopen?** Reopen from validation or closure and preserve the disputed outcome.

## Controls and operations
31. **How are roles enforced?** API dependencies identify the user and the action handler checks role and ownership.
32. **Why Argon2?** The CLI stores a salted password hash and the service verifies it at login.
33. **Can text authorize a tool?** No. The action boundary is independent of retrieved instructions.
34. **What is audited?** Transitions carry actor, time, old and new states and evidence. Database operators remain trusted.
35. **Why Gemini then Groq?** The requested priority is explicit and HTTP adapters isolate provider differences.
36. **How are calls bounded?** Daily reservations, timeouts and bounded retries. A 429 advances to the next provider.
37. **How is quality measured?** Exact labels and macro F1 on 25 synthetic examples, plus independent workflow assertions.
38. **What dominates latency?** Network requests can take seconds. The benchmark measures only local classification.
39. **What limits scale?** A process lock serializes actions. Shared sessions, durable jobs and transactional writes would be needed for replicas.
40. **How are PRs constrained?** An admin explicitly publishes a tested fix to a dedicated sandbox draft branch. The PR changes only sandbox/ledger.py, and sandbox CI requires the patched function to pass the trusted cases.
41. **How does CI gate deployment?** A successful main push triggers an opt-in workflow that checks current SHA and readiness revision.
42. **Where do secrets live?** Local ignored environment files or hosting secrets. CI tests require no model credentials.
43. **How would you roll back?** Revert through review, run CI again, verify revision and check preserved cases.
44. **What still needs validation?** Broader inference quality, production load handling, cloud deployment and rollback.

## Live modification
Add a new clarification condition in app/agent.py inside local. First write a failing regression in tests/test_agent.py for a novel request with a missing unit. Verify the next turn supplies that unit and stops repeating the question. Run python -m pytest tests/test_agent.py -q, then the full suite and evaluation. Explain any changed confusion-matrix cells and show a fresh conversation.

## Offline triage and new probes
45. **How does offline classification work now?** app/rules.py scores weighted cue phrases per category, counts the latest message twice and returns the matched cues as the explanation. The top two scores give the confidence margin.
46. **How do you know it is not overfitted?** Partly, I do not. A held-out set was written before the revision and scored once (9/30 before, 29/30 after). But the same author wrote both the cases and the cues, so the report labels the figure optimistic. Unseen statements during the interview are the honest test.
47. **Show an incorrect response.** "It would be great to have an auto-dialer for broken promises" is classified as a bug because "broken" is a failure cue. The low margin shows in the confidence, the alternatives list includes feature, and a human can correct it through feedback.
48. **What does the WhatsApp probe show?** A delivery complaint starts as a bug. The sandbox reports 2 queued messages and a missing template_id, so the label is revised to configuration and an admin change is recommended. The agent never edits configuration.
49. **Why not let the model write the PRD directly?** It would mix facts with guesses. The service keeps the model's items, but anything presented as a fact must quote the speaker or it is downgraded to a proposal, and proposals only become agreed through an independent approver.
50. **What happens after a PRD is approved and someone adds new information?** A new version is created, the case returns to pending approval and existing tickets are marked "needs re-approval". Agreed items remain unless someone contradicts them, which opens a conflict.
51. **Change a core workflow live: how would you add a new defect?** Add a defective function to sandbox/ledger.py, its trusted cases to sandbox/acceptance.json, map the tool name in app/repair.py FUNCTIONS and route the tool in app/agent.py TOOLS. The repair loop, isolation and publication need no change.
52. **What if the model writes malicious code?** The static check rejects imports, dunder access and dangerous builtins before anything runs. A test (test_unsafe_model_code_is_never_run) shows such a candidate is recorded as failed and never executed.
