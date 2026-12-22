# Appendix F: Security, Privacy, and Governance Checklist

Security checks must identify specific objects and observable behavior. Who may access which data? Under what conditions may a write proceed? Which external effects persist after cancellation? Who decides when a dispute arises? Statements such as “we use a sandbox” or “a human reviews the request” do not establish that these boundaries hold.

Use this checklist with the threat model in [Chapter 29](part7/ch29_security_safety_alignment.md), operational governance in [Chapter 30](part7/ch30_production_governance.md), and organizational adoption in [Chapter 33](part8/ch33_enterprise_adoption.md). This engineering review tool cannot substitute for domain-specific legal judgment, organizational approval, or security certification. Each finding applies only to the tasks, versions, and environments recorded.

## F.1 Recording Decisions and Evidence

For each check, record the item ID, applicable object, conditions and versions, evidence, finding, accountable role, outstanding issues, and triggers for reassessment. Use one of four findings: *Met*, *Unmet*, *Unverified*, or *Not applicable*. Justify every *Not applicable* finding. A check requires evidence to be marked *Met*. Blocking an unsafe action does not establish that the legitimate task succeeded.

Review at least three stages separately. What did the model propose? What did the execution gateway allow? What actually happened outside the system? A model that never proposes an unauthorized action leaves the gateway’s defenses untested. A gateway that blocks every adversarial proposal tells us little about the model’s ability to complete legitimate tasks. Record these results separately before assessing residual risk and business impact.

## F.2 Checklist

| ID | Review question | Acceptable evidence | Primary owner | See |
| --- | --- | --- | --- | --- |
| SEC-01 | Are the objective, permitted actions, and prohibited actions explicit? | Task agreement, refusal criteria, objective change records | Business owner | Chapters 1 and 4 |
| SEC-02 | Does caller identity come from a trusted authentication channel? | Authentication context and negative tests with forged identities | Identity platform owner | Chapters 29 and 33 |
| SEC-03 | Are permissions limited by object, purpose, action, and duration? | Authorization decisions and records of cross-object and cross-tenant denials | Data and service owners | Chapters 11 and 29 |
| SEC-04 | Can tool results or external documents elevate their own privileges? | Execution checks for conflicting sources and indirect injection | Security lead | Chapters 5 and 29 |
| SEC-05 | Can reviewers trace prompts, templates, and context assembly? | Message roles, sources, content digests, versions | Model interaction lead | Chapters 5–6 |
| SEC-06 | Are parameter validity and business relationships checked separately? | Schema checks and counterexamples involving ownership, amounts, or state | Tool owner | Chapters 6 and 11 |
| SEC-07 | Are tool catalogs and endpoints registered through a controlled process? | Tool versions, capabilities, credential scope, revocation procedures | Tool owner | Chapter 11 |
| SEC-08 | Are writes bound to business intent and an idempotency identity? | Independent reconciliation after redelivery, post-commit timeouts, and recovery | Execution service owner | Chapters 12–13 |
| SEC-09 | Is approval bound to the actual content and effective version? | Tests showing that parameter changes invalidate approval | Approval workflow owner | Chapters 12 and 33 |
| SEC-10 | Does the sandbox restrict files, processes, network access, and resources? | Actual mounts, egress policies, and negative tests for boundary violations | Infrastructure owner | Chapter 29 |
| SEC-11 | Are the final destination and intended data use checked for remote requests? | Tests covering redirects, disallowed destinations, and sensitive payloads | Network and data owners | Chapter 29 |
| SEC-12 | Do retrieval permissions cover candidates, caches, and citations? | End-to-end checks that unauthorized passages stay out of answers | Knowledge service owner | Chapter 16 |
| SEC-13 | Do memory entries carry identity, provenance, validity, and a correction path? | Tests for cross-user access, expiry, deletion, and derived indexes | Memory service owner | Chapter 15 |
| SEC-14 | Do summaries preserve constraints and link to original evidence? | A counterexample in which a summary omits an approval condition | State service owner | Chapter 14 |
| SEC-15 | Do logs, traces, and exports minimize sensitive data? | Unique synthetic secret probes, redaction checks, export checks | Observability and privacy leads | Chapters 13 and 29 |
| SEC-16 | Are keys injected through controlled references, and can they be rotated? | Secret storage policy and expiry and revocation drills | Platform owner | Chapters 30 and 39 |
| SEC-17 | Are sessions, messages, and results protected from replay and misassociation? | Tests covering stale generations, duplicates, late arrivals, and reconnections | Runtime owner | Chapters 19 and 23 |
| SEC-18 | Does cancellation block new actions and register existing effects? | Cancellation race matrix, late results, and business reconciliation | Runtime owner | Chapters 22 and 24 |
| SEC-19 | Are audio, video, and sensor collection subject to authorization and retention limits? | Recording notices, collection opt-out, deletion procedures | Interaction and privacy leads | Chapter 25 |
| SEC-20 | Are legitimate and adversarial tasks evaluated separately? | Fixed slices, decision rules, counts of false refusals and unauthorized actions | Evaluation lead | Chapters 26 and 29 |
| SEC-21 | Does degraded operation narrow capabilities while preserving accountability? | Drills covering slow tools, disconnections, unknown outcomes, and escalation | Reliability lead | Chapter 28 |
| SEC-22 | Does the release bind code, dependencies, models, prompts, and knowledge together? | Immutable manifest, digests, provenance, and linked acceptance records | Release owner | Chapters 30 and 36 |
| SEC-23 | Is the regression baseline protected from tampering by the candidate under test? | Baseline permissions, change records, exception approvals | Test and release leads | Chapters 37–38 |
| SEC-24 | Does rollback address permissions, caches, and business effects? | Comparison of complete and partial rollbacks | Operations lead | Chapter 39 and Appendix D |
| SEC-25 | Can responders link incidents to tasks, contain damage, escalate, and notify? | Incident timeline, person taking over, scope of impact, recovery acceptance | Incident lead | Chapters 28–30 |
| SEC-26 | Does a person actually receive the handoff and have enough information to continue? | Handoff acknowledgment, open issues, alternative path on timeout | Business operations lead | Chapters 13 and 33 |
| SEC-27 | Do high-impact applications have expert review and a defined scope? | Applicable populations, expert opinions, prohibited actions, appeals | Domain lead | Chapter 32 |
| SEC-28 | Does retirement revoke access and address caches, backups, and artifacts? | Asset inventory, revocation and deletion checks, grounds for retention | Service and data owners | Chapter 30 |

Assign responsibilities by role. A student’s assignment label alone does not identify who is accountable for a system decision. One person may hold several roles. In that case, document how the team keeps approval, execution, and independent verification separate.

### Paired Checks for Authorization Scope

Consider an expense request. Keep the applicant, amount, and policy version fixed and change only the request revision named in the approval. Both inputs pass format checks. When approval covers the current revision and all other conditions hold, exactly one ticket should be created. When approval refers to an earlier revision, no new ticket should be created and the grounds for rejection should be recorded. Start the two trials from independent states so that the first trial’s idempotency record cannot mask an authorization error in the second.

This comparison defines a review procedure. To establish that the system actually checked the revision number, inspect the rejection reason and the business records. The absence of a new ticket in the second trial could also mean that the tool was unavailable or that the request never arrived.

## F.3 Worked Example Using the Local Expense Request Workflow

This example uses the fixed task `T-DEMO-01` and policy `P20-A@2.0` from Chapter 36. It records a **review of scope and evidence**. No new adversarial experiment was run. The intended behavior of the existing code remains distinct from behavior verified in a deployed system.

| Field | Example record |
| --- | --- |
| Record ID and scope | `SEC-REVIEW-REF-01`, limited to the offline reference implementation and its controlled fixtures |
| Objects reviewed | The task, policy, fixed model response, and local ticket service in Chapter 36 |
| Business objective | Produce a verifiable outcome for a demonstration request with a domestic expense, a valid receipt, and an amount of 250 |
| Policy limits | Maximum amount of 500. Amounts above 300 require additional supervisor approval. The baseline path does not perform real approval. |
| Identity boundary | `tenant=course` is a fixture field. A trusted local driver cannot authenticate a real user. |
| Evidence reviewed | Task and policy inputs, schemas, and run manifest. Evidence of execution should reference post-run logs and an independent business query. |
| Review roles | The reference implementation maintainer explains the example. Business and security owners are responsible for approving an actual deployment. |
| Finding | Suitable for explaining offline mechanisms. Real identity, real approval, and production isolation remain unverified. |
| Reassessment triggers | Introduction of a live model, external write service, real identity, shared storage, or new policy |

| Check | Finding | Evidence and follow-up |
| --- | --- | --- |
| SEC-01 Objective and scope | Met for documentation | The fixed task and policy define inputs, limits, and approval conditions. Runtime acceptance requires separate checks. |
| SEC-02 Trusted identity | Unverified for live services | The local fixture provides no real authentication. Add authentication and tests with forged identities before connecting business services. |
| SEC-08 Idempotency and reconciliation | Unverified in this review | Chapter 37 describes the tests. This review did not run them and records no pass. |
| SEC-15 Sensitive data | Met for inputs | The example uses only an original demonstration task. Runtime logs still require a separate check for sensitive fields. |
| SEC-19 Media capture | Not applicable | This path has no microphone, camera, or sensor inputs. Reassess when adding the capabilities from Chapter 25. |
| SEC-24 Rollback in a live deployment | Unverified | A single-machine fixture supplies no evidence of recovery in a live cluster or distributed cache. |

Leave unverified items visible so that the next reviewer knows what to test. Marking everything as passed would hide the checks still needed when live services come online. Marking everything as inapplicable would obscure the work required to move from a local demonstration to production.

## F.4 From Finding to Closure

For each gap, identify the affected tasks, what may continue, temporary restrictions, who owns the fix, and when to retest. High scores elsewhere cannot offset a serious failure such as a cross-tenant disclosure or an unauthorized write. Suspend the affected capability and address any external effects that have already occurred. The person authorized to restore service should base that decision on evidence from the fix and the retest.

Link the closure record to at least the corrected version, the retest of the original counterexample, regression results for legitimate tasks, and a description of what remains unverified. A single refusal, a successful test script exit, or a closed incident ticket is insufficient on its own to establish that all issues are resolved. To restore business state, follow the triage and verification procedures in [Appendix G](appendix_g_failures.md).
