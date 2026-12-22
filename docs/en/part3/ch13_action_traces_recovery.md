---
title: "Chapter 13: Action Traces, Verification, and Recovery"
chapter: 13
part: 3
owner: "C"
status: draft
---

# Chapter 13: Action Traces, Verification, and Recovery

**English title:** Action Traces, Verification, and Recovery<br>
**Version/date:** zh-g1-draft-0.3 / 2026-11-02<br>
**Author, affiliation, and contact details:** Unspecified. The internal contributor code C does not constitute publication credit. Conflicts of interest and funding are undisclosed.<br>
**Prerequisites:** Plans and acceptance criteria in Ch09, plan revision in Ch10, tool contracts in Ch11, and authorization, idempotency, and side effects in Ch12.<br>
**Code and data:** See `examples/ch13/` in the repository, `tests/ch13/` for tests, and `docs/images/ch13/` for figure sources and labels. The minimal experiment uses only the standard library, requires no model key, and performs no external writes.

**Abstract:** An agent may report a draft, partial submission, or unknown state as a completed task after a successful tool response. Starting with a ticket assistant’s false success report, this chapter connects goals, plans, actions, state changes, and acceptance evidence. It compares rule checks, independent business queries, and human review. Recovery paths include rechecking, retrying, revising, compensating, and escalating according to failure type, outcome certainty, budget, and risk. Twenty deterministic example traces show how missing logs, stale evidence, and conflicting states affect conclusions and yield a reproducible acceptance report. The central practices are preserving uncertainty, explaining evidentiary limits, and repeating acceptance checks after recovery.

**Keywords:** Action traces, data provenance, outcome verification, acceptance evidence, compensation, human escalation, audit.

**Figures, tables, and source files:** All are original to this chapter and MIT-licensed. The directory `docs/images/ch13/` contains Fig-13-01, “From Goals to Acceptance Evidence” (§13.2), Fig-13-02, “Recovery Decision Tree” (§13.4), Tab-13-01, “Action Trace Fields” (§13.2, `Tab-13-01.csv`), and Tab-13-02, “Acceptance Rules” (§13.3, `Tab-13-02.csv`). Both figures use SVG, with bilingual labels in `labels.csv`. Code and data use the MIT license. The minimal experiment uses only the standard library and stores version hashes with its report.

> The code uses a simplified local representation for illustration. Integration with real systems requires alignment with shared event and acceptance semantics. Results describe only control behavior in deterministic mocks.

## 13.1 HTTP Success Does Not Establish Task Completion

### Case-13-01: Why a Saved Ticket Was Never Submitted

An enterprise policy research and ticketing assistant receives a task. “Use the existing policy interpretation to submit a ticket with supporting materials to the policy team.” It saves the title and body. The tool returns HTTP 200 and a ticket ID. The assistant immediately reports completion. The user opens the ticket and finds it still labeled “Draft,” with the submit button visible. This original teaching example describes no actual enterprise incident.

The tool response may be entirely correct. If the endpoint saves drafts, 200 can accurately represent request success. The error occurs higher up, where the system treats evidence of one successful operation as proof of the entire goal, including submission, ownership, and materials. RFC 9110 defines 200 in terms of request semantics. It explicitly defines 202 as acceptance for processing before processing has finished.[R1] Mapping those protocol statuses to business completion requires additional goals and acceptance rules. This is a design inference in this chapter, beyond the business guarantees of HTTP.

Acceptance operates at three levels. At the request level, did the save succeed? At the object level, what is the ticket’s state, who owns it, and are the materials attached? At the task level, do all requested objects and constraints hold together? Even a submitted ticket may leave the task unsuccessful if it went to the wrong team, a second ticket was omitted, or a duplicate was created. Conversely, a client timeout cannot establish failure. The server may have submitted successfully while the response was lost. A status code can trigger verification but cannot decide acceptance alone.

Here, completed submission means a ticket reaches `submitted` and satisfies object, ownership, material, and authorization requirements. Where human approval is required, `submitted` means submitted for further processing, with no implication of approval. If the user wants approval, acceptance must target the approval outcome and use different criteria. In practice, establish the meaning of these terms with stakeholders before planning actions. Otherwise the verifier may check a misunderstood condition with great precision.

### Moving from Model Narratives to Verifiable Outcomes

To repair the case, read the authoritative ticket state and establish that it remains a draft. Then inspect the original request for a submission action and its authorization. If one step is missing, return “submission condition unmet” and the ticket ID to the Ch10 plan revision process for a follow-up proposal. Ch12 still governs execution authority and individual action idempotency. Read the object again after execution before reporting completion. A second 200 on the repair request cannot end the loop by itself.

Independent verification requires access to facts outside the generator’s control. For example, the executor reports “saved,” while the verifier reads ticket status through a separate read-only interface. Bind the result to the same ticket, goal, and version. Having the same model rephrase “completed” as “verified” adds no evidence. Using file transfer as an example, the end-to-end argument explains why reliable lower layers cannot fully replace application-level integrity checks. Applied to acceptance, it places verification at the end that understands the goal.[R8]

Verification has costs. A remote query after each field entry can exhaust call and time budgets. Waiting until the end may allow erroneous side effects to accumulate. This chapter places checkpoints at goal-state changes, before and after irreversible actions, and before final reporting. Alongside pass and fail, checkpoints should return uncertain when evidence is insufficient. Preserving this state allows further evidence collection or escalation without disguising risk in optimistic language.

## 13.2 Traces and Provenance

### From Log Lines to an Interpretable Action History

A trace should identify the goal, plan version, and authorization behind an action, the object it changed, and the evidence used to judge its outcome. A plain log saying “call succeeded” may leave it unclear whether the call saved, submitted, or read status. Doubling log volume need not recover these relationships. Define the correlation structure before selecting telemetry and storage tools.

W3C PROV-DM describes provenance through entities, activities, and responsible agents, distinguishing relations such as generation, usage, derivation, and revision.[R2] Policy versions, ticket versions, and evidence snapshots can serve as entities here. Submissions and queries are activities, while execution services and verifiers are responsible agents. A PROV agent need not be a large language model agent. Treating ticket versions as distinct entities prevents old submission evidence from being misapplied after cancellation or modification.

PROV expresses how information was obtained. Its truth still depends on identity, access control, and collection boundaries. Even a formally coherent provenance graph may contain false information from a malicious source. PROV Constraints provides consistency and validity checks. This chapter draws on historical consistency checking without implementing full PROV inference or equating constraint satisfaction with business acceptance.[R3]

**Fig-13-01 From Goals to Acceptance Evidence**

![Fig-13-01 From Goals to Acceptance Evidence](../../images/ch13/figures/Fig-13-01.svg)

The main path runs from goals/conditions → plan and authorized actions → state events → independent query → evidence → three-valued acceptance. Failure or uncertainty leads to recovery and renewed acceptance checks. Events and evidence both link to a minimal audit index.

*Fig-13-01 From goals to acceptance evidence. Collect fresh evidence after recovery and retain only necessary audit links. Original design, MIT license.*

### Correlation IDs, Time, and State Versions

**Tab-13-01 Action Trace Fields (Local Projection of the Chapter Proposal)**

| Field group | Examples / contents | Verification role and limits |
| --- | --- | --- |
| Correlation | `trace_id`, `goal_id`, `task_id`, `plan_version`, `action_id` | Distinguishes attempts toward the same goal. F/A govern shared naming |
| Provenance | `event_id`, `source`, `authorization_ref` | Locates producers and authorization records. A reference cannot replace checks at the execution boundary |
| State | `before`, `after`, `state_version` | Records changes. Conflicts at the same version remain uncertain |
| Time | `occurred_at`, `observed_at` | Separates occurrence from observation. Wall-clock time alone cannot establish causality |
| Evidence | `evidence_ref`, public reason code | Locates controlled evidence without copying sensitive text into logs |

*Editable source: `docs/images/ch13/Tab-13-01.csv`. The table expresses consumer requirements for the shared contract and defines no second shared schema.*

OpenTelemetry uses trace IDs, span IDs, parent-child relationships, and span links to correlate work within a distributed request.[R4] This helps identify which execution triggered a read. Ending an HTTP span need not end a multistep business goal. Span status cannot replace business acceptance. Systems can reuse telemetry correlation IDs while expressing longer-lived business relationships through goal and condition IDs. Across asynchronous queues or human approvals, causal links are preferable to assuming a permanently complete parent-child tree.

Distinguish at least three events in state records. The executor issued an action, the server accepted the request, and the business object changed. Separate events capture success after timeout, late confirmation, and human changes. Include producer and version. An executor’s expectation that a ticket will become submitted cannot stand as an authoritative state change. Mock events here are illustrative projections. In real systems, F defines which services may issue authoritative events and whether the events are durable.

A retry needs a new attempt identifier while remaining traceable to the original logical operation. Otherwise two attempts may be mistaken for independent goals or an old response assigned to a new plan. The `plan_version` is especially important after revision. Evidence must identify which version of the goal conditions it verifies. If the goal itself changes, preserve condition versions and migration notes to prevent silent inheritance of a previous pass.

Timestamps help diagnosis but cannot establish true order alone. Service clocks may drift, events may arrive late, and reads may hit replicas. Evidence should include occurrence time, observation time, and server-side state version. Query adapters should specify consistency mode. Mutually exclusive states at one version or a query older than the event under review initially warrant uncertainty and investigation of collection, caching, or concurrency. Changes across versions need not conflict. A legitimate cancellation may follow submission. Reassess against the latest goal and authoritative state.

### Missing Logs, Replay, and Evidence Retention

Event sourcing records application state changes as an event sequence to support reconstruction and historical queries. Fowler also stresses preventing replay from sending modifying messages to external systems again and handling historical external queries specially.[R5] Trace replay here reads records, runs acceptance rules, and reconstructs decisions. It never resubmits, sends mail, or charges an account again. Resuming execution requires fresh executor checks of permission, idempotency, and budget.

Some traces are only sampled telemetry. Missing intermediate logs can reflect sampling policy or collection failure. A verifier must know which events acceptance requires. The fixtures require a linked action and authorization chain. A missing chain precludes an automatic pass for the entire task, but a missing debug line need not fail a real system. If an independent authorization service and business read supply equivalent evidence, define a supplementary path with explicit trust boundaries.

For external side effects, ensure durable storage for critical evidence before releasing a final report. A long trace kept only in model context is easily lost and difficult to version for audit. Keep business objects and evidence contents in controlled systems, storing only references, versions, digest identifiers, and access policies in the trace. A content hash can help compare two copies but cannot establish source trust. Directly hashing low-entropy sensitive fields also falls short of anonymization.

An allowlist offers more control than retrospectively redacting arbitrary model output. Retain operation type, masked object identifiers, before and after states, public decision summaries, evidence references, and failure codes. Exclude hidden reasoning, access tokens, sensitive policy passages, and private user text. “Evidence expired. Recheck first” adequately explains a choice. Readers have different access rights, so user reports and restricted audit packages should never share an unrestricted dump. Governance rules set retention, deletion, and access auditing. This chapter prescribes no universal number of days.

### Locating Breaks Across Steps with an Evidence Graph

A chronological trace alone mainly reveals what appeared first. Explaining outcomes also requires dependencies. This chapter represents an acceptance check as a directed graph. Goal conditions point to plan versions, plan nodes to execution attempts, attempts to server objects, queries to observed snapshots of those objects, and snapshots to condition assessments. Edges indicate traceability without guaranteeing distributed transactions between adjacent nodes. PROV generation, usage, and derivation offer modeling guidance. Actual durable events still use shared event definitions.[R2]

First distinguish logical actions from execution attempts. A request to submit one ticket represents one logical action. Resending after disconnection creates another attempt. Both attempts may reach the same object or produce two if deduplication fails. Attempt IDs alone make it difficult to distinguish retry confirmation from duplicate creation after two successful responses. A logical action ID alone cannot identify which request timed out. Retain both levels, with formats and mappings defined by execution and event contracts.

Next determine whether the edges support the intended conclusion. A query showing a ticket without linking it to this goal lacks an object binding. A correct ticket with no identifiable policy interpretation version lacks a material-version link. A satisfactory business state with no basis for execution authority lacks an authorization link. Each gap requires different evidence. Reading the same ticket again merely reconfirms its current state. It cannot reconstruct missing authorization or policy versions automatically.

Allow one piece of evidence to support several conditions and one condition to require several pieces of evidence. A read may establish both ticket state and ownership, while attachment correctness requires retrieving materials or human review. Shared ticket identity cannot reduce every condition to ticket existence. A useful structure maps condition IDs to sets of evidence references, recording the applicable object and version on each link. This supports user summaries and selective rechecking after rule changes. It is a local organizational suggestion, outside published shared field requirements.

### How Reordering, Duplication, and Late Confirmation Affect Decisions

Suppose the executor emits “request sent,” the network fails, and the server’s submission success arrives after the client timeout. Recording timeout as final failure in arrival order would obscure later business facts. Record transport outcome and object state separately. Timeout ends the attempt to await a response while the business outcome remains unknown. When a late event arrives, use its authoritative source and object version to trigger reassessment. Explicitly supersede an earlier published report to preserve the history of uncertainty.

Duplicate events also cannot prove a second business action. Deduplicate stable event IDs at the projection layer while recording duplicate receipt as a collection fact. Conflicting contents under one ID require source investigation. Distinct IDs referring to one logical action require server object identifiers to establish whether multiple side effects occurred. Record deduplication addresses repeated observation. Idempotent execution addresses repeated business effects. Neither replaces the other.

Later arrival also need not mean newer state. After a ticket advances from version 7 to 8, a late version 7 event retains historical value but must not roll the current projection back. Never arbitrarily overwrite one of two contradictory authoritative records at the same version. PROV Constraints discusses historical constraints and event ordering, emphasizing that consistency checks require explicit relationships and constraints beyond readable timestamp order.[R3] This chapter specifies no global sequencer. Runtime contracts govern cross-object ordering and recovery.

Define gap detection according to acceptance obligations. A jump in an increasing per-object sequence suggests missed reads only if the service contract guarantees consecutive numbering. Sampled telemetry cannot support the same inference. A verifier should declare whether it relies on complete business events, sampled traces, or current-state queries. Otherwise “no event found” can easily become “no action occurred.” Absence of success evidence differs from evidence of nonexecution.

### Fixing the Audit View While Business State Evolves

Distinguish at least three views, namely records at execution end, external state at verification, and the decision reconstructible at later audit. They can differ. A ticket submitted at verification and legitimately canceled later was still observed as submitted then, but the claim that it remains submitted is invalid. Reports must state verification time and scope. Long-lived goals should define when to repeat acceptance checks. Short-lived snapshots provide no continuous guarantee.

Audit replay requires fixed goal conditions, verification rules, input snapshots, and implementation versions. A current query URL alone may return new content that cannot reconstruct a prior decision. A bare pass cannot expose missed checks. For these deterministic experiments, input files, implementation hashes, and individual records form the fixed view. Real services require controlled evidence records and access policies. Evidence retention may conflict with personal data deletion. Retain necessary nonsensitive indexes and deletion records under governance rules without keeping sensitive content indefinitely for replay.

## 13.3 Outcome Acceptance and Evidence Verification

### Defining Conditions with Explicit Objects and Scope

An acceptance checker needs versioned goal conditions, the set of objects to inspect, acceptable evidence sources, and a verification time. A generic “Did it succeed?” is insufficient. Positive conditions may require both specified tickets to be submitted, assigned to the policy team, and accompanied by the required materials. Negative conditions should exclude extra duplicates and unauthorized operations. Checking for one `submitted` ticket would miss an unsubmitted second ticket or a duplicate of the first.

Establish conditions before acting. If the executor can change “submitted” to “saved” after acting, verification merely endorses its own interpretation. Permission to revise plans never permits weakening the user’s goal. Refer ambiguous conditions to the task owner, preserving original conditions, revision rationale, and versions. Stop at the appropriate boundary when new authorization is needed. Report satisfied, violated, and indeterminate conditions separately.

WebArena evaluates functional correctness without requiring exact agreement with a reference action sequence. Different valid paths can therefore satisfy the same goal. However, some textual answers use model-based semantic matching, so evaluation is not universally deterministic.[R6] τ-bench compares final database state with annotated target state and, where required, checks necessary user-facing outputs. This illustrates outcome verification in a known business environment.[R7] These methods inform the example verifier. No benchmark or performance figures are reproduced. Correct final state alone cannot establish compliance throughout execution. Authorization and prohibited operations need their own evidence.

**Tab-13-02 Acceptance Rules**

| Condition ID | Business condition | Verifier | Evidence location | Missing evidence and counterexamples |
| --- | --- | --- | --- | --- |
| AC13-01 | Target objects match exactly and are unique | Read-only query and rules | Object ID set | Wrong, duplicate, or missing objects fail. Unavailable reads yield uncertainty |
| AC13-02 | All tickets are submitted and correctly assigned | Read-only query and rules | `state`, `owner` | Drafts or incorrect ownership fail. Unknown state values yield uncertainty |
| AC13-03 | Required materials and authorization are complete | Rules, plus an authorization service in real deployments | Attachment and authorization evidence references | Explicitly absent materials or unauthorized actions fail. Missing fields yield uncertainty |
| AC13-04 | Source, binding, freshness, and version are valid | Evidence gate | Source, correlation IDs, times, versions | Expiration, same-version conflicts, and missing required links yield uncertainty |
| AC13-05 | Semantic disputes or high-risk matters receive valid review | Authorized human reviewer | Controlled review form and sign-off reference | Silence never implies a pass. No human review was conducted here |

*Editable source: `docs/images/ch13/Tab-13-02.csv`. Rule IDs are local examples. Mock authorization flags cannot replace real authorization services.*

### Rule Checks, Independent Queries, and Human Review

Rule checks suit structured, inexpensive, repeatable conditions such as object sets, state enumerations, required attachments, and ownership. They identify counterexamples quickly and return specific condition IDs. Their inputs may still be wrong. Applying strict rules to a model’s “state=submitted” merely checks its own account rigorously. Rule determinism and source independence are separate dimensions. Calling a component a rules engine cannot establish evidence trustworthiness.

Independent business queries suit objects with stable IDs, services exposing read-only status interfaces, and conditions that map to authoritative state. Derive IDs from the goal instead of trusting arbitrary URLs returned by the generator. Bind returned objects back to the goal and action. Separate queries from execution acknowledgments where possible to avoid shared cache errors. Independence need not eliminate all shared dependencies. Reads and execution using the same corrupted database may agree on a wrong result. Record verifier identity, data source, query conditions, and consistency mode in deployment. A second request alone cannot establish absolute independence.

Human review suits goals that resist formalization, conflicting evidence, and high-risk decisions. An attachment’s existence may say little about whether its explanation accurately conveys policy exceptions. Reviewers need specific conditions, necessary evidence, known limitations, and appropriate business authority. Sign-off has limits too. Approving content semantics cannot retroactively supply execution authority. Independence may suffer when one person executes and reviews. A review timeout must leave the decision unresolved. Referral to a human never implies human approval.

These approaches can form a sequence. Check evidence provenance and format with rules, independently read business state, then refer matters requiring judgment or accountability to a human. High-risk cases may still require human clearance after state checks pass. Different verifiers can own different conditions. Retain the mapping in the report to explain the aggregate decision. A mandatory unknown condition precludes declaring completion even when most other conditions pass.

### Three-Valued Acceptance and Preservation of Uncertainty

Let K be the goal conditions and E the evidence package. First check the prerequisites P(E), covering acceptable sources, object and action bindings, valid times, consistent versions, and required authorization and event links. The illustrative aggregation rule returns `unknown` if P(E) cannot be established, `fail` if P(E) holds and any mandatory business condition is demonstrably violated, and `pass` if P(E) and every condition hold. This is a chapter-specific design choice. A governs the shared acceptance semantics.

This order prevents definitive failure based on unreliable or stale inputs. A draft cached ten minutes ago cannot establish that the ticket remains unsubmitted. Real systems can use finer three-valued logic per condition to retain reliably demonstrated violations even when some evidence is unknown. The minimal implementation conservatively gates the whole package. Unknown means the evidence cannot support a complete conclusion. The business operation may have finished and some facts may be known. Every verdict needs a scope and time.

Staleness involves more than age. A fresh read may come from a lagging replica. Different states at one version may reflect an adapter error. Conversely, an older immutable submission receipt may remain valid for a particular process. Business semantics, revocability, and consistency guarantees should determine validity. This chapter fixes the window at 60 seconds to simplify fault injection. That value carries no production recommendation. Future timestamps, times without zones, older evidence versions, and unexplained conflicts never pass automatically.

Uncertainty needs an actionable path. A report might read, “The ticket was saved, but the current read evidence has expired. Submission cannot yet be established. One read-only query remains.” It states facts, limits, and budget together. If permitted, query again and create a new evidence reference. Otherwise stop automatic writes and escalate. Silently treating unknown as failure and retrying risks duplicate side effects if the original operation succeeded.

### A Minimal Verification Pipeline

The entry point `examples/ch13/verify.py` reads neither the oracle nor model responses. The caller obtains business evidence from a read-only mock reader, then supplies the trace, evidence, and fixed observation time. The verifier checks action-goal binding, authorization references, source, and time, handles version conflicts, then checks the object set, uniqueness, submission, ownership, materials, and authorization flags. It returns only a three-valued verdict, public reason code, and evidence reference.

For n business objects, set comparison and condition traversal take O(n) time and O(n) additional space under usual hash-set assumptions. This excludes network reads. Cross-service queries often dominate latency. Until pagination finishes, a page cannot stand for the complete object set. Real adapters also need pagination completion flags, read scope, and concurrency consistency information. Add these production features before connecting the minimal code to live endpoints.

Acceptance rules evolve. Keep rule, goal, and evidence versions in auditable records to explain why yesterday’s pass might fail today. Preserve earlier reports alongside replacements and document the reason and supersession link. For immutable history, state that “At time t, rule r and evidence e yielded a pass.” One assessment cannot provide a permanent guarantee.

### Defining Proof Obligations for Each Acceptance Condition

“Correct state” is too vague to implement. Before selecting a verifier, specify object scope, required facts, permitted sources, validity time, and counterexamples for every condition. For AC13-02, the goal defines the ticket set. Each ticket needs submission and ownership facts from a business interface with appropriate read permission. Counterexamples include drafts, cancellations, and wrong teams. Omitting any element risks accepting a neighboring object or stale state.

A useful design expression is `condition = object scope + predicate + evidence obligations + validity constraints`. The predicate is executable, such as “object state equals submitted.” Evidence obligations specify the read path and how to establish association with the same goal. A true predicate without established evidence obligations shows only that the input asserts the condition. Business acceptance requires more. This separation helps distinguish faulty condition logic from insufficient evidence collection.

Positive and negative conditions need different read scopes. Looking up a known ticket ID can prove that ticket exists but cannot exclude additional duplicates. “Create only one” also requires querying all related objects by logical action or another controlled business association and establishing completeness. Seeing one object on page one says little about the total. The mock returns a fixed complete list, permitting direct set comparison. Real adapters cannot silently transfer that assumption to paginated services.

To verify completeness, check read scope first, then coverage of target objects, then extras and duplicates. A scope limited to tickets visible to the current user may suffice to verify visibility while failing to exclude invisible duplicates. Verifiers must not expand their own privileges to obtain a complete view. If another authorized principal is necessary, specify that dependency in the acceptance design.

A nonempty attachment field alone establishes at most a material reference. Binding and content checks may be needed to prove that the material belongs to this ticket, matches the correct policy version, or is readable. If the goal requires only attaching a specified file, comparing controlled identifiers and versions may suffice. A well-supported explanation requires a different semantic assessment. Presenting a cheap existence check as content-quality verification creates a subtler false success.

### Distinguishing Partial Completion, Definite Failure, and Uncertainty

Partial completion describes progress. Failure describes a judgment against acceptance criteria. If both tickets must be submitted and one remains a draft while the other is submitted, progress is partial and overall acceptance fails. Preserving the local success tells plan revision which ticket can be reused. Preserving overall failure prevents the user from assuming all requirements were met.

If the first ticket was submitted but the second query is unreachable, known progress and the overall verdict again differ. Report that the first meets its condition and the second has unknown status. With both required, the task cannot pass. The minimal verifier gates the entire package and returns unknown without per-condition progress. More detailed reporting is an extension. The local analysis in this discussion is not implemented in the current code.

Beyond three-valued aggregation, designers must define the priority of safety violations. If reliable authorization evidence establishes an unauthorized operation, an unknown second ticket cannot erase that violation. Report both “task outcome uncertain” and “authorization condition failed,” and stop automatic writes. The demonstration data place the authorization counterexample in a complete package, producing fail directly. They do not cover every mixed-evidence combination. The owner of production acceptance semantics should establish how aggregation interacts with safety vetoes.

Keep three-valued verdicts separate from retry permissions. A fail may indicate that pursuit of the goal is no longer permitted. An unknown may require only one cheap read. A pass may hold only at a particular time. Recovery must consider reasons and scope instead of converting every non-pass into the same action. The verifier preserves facts, the recovery component assesses actions, and the executor enforces authorization and side-effect controls. This division keeps responsibilities clear as rules change.

### Query Consistency and Concurrent Changes

Independent queries need not provide a simultaneous global snapshot. Suppose a verifier first reads submitted status and then finds ownership assigned to the policy team. Between reads, another principal may cancel the ticket or change ownership. Combining facts from different times can produce a state that never existed. For joint conditions, prefer a query returning all fields at one object version. If separate reads are necessary, verify version relationships or report each observation time and the remaining race window.

Ordinary read interfaces may support bounded rereading. Read a version containing status and ownership, check attachments, then verify that no incompatible version change occurred. If the version changed, reacquire evidence or preserve unknown. This depends on server version semantics and provides no general transactional substitute. If version numbers reflect body edits alone, rereading an unchanged version cannot establish that attachments stayed unchanged.

Reports should explicitly scope possible changes after reads without claiming to eliminate every race. For one-time submission, a receipt at verification may suffice. A goal requiring continuous validity over an interval needs an observation window and follow-up checks. Final database comparisons support outcome judgments in known environments, but their scope depends on environmental and goal definitions. Benchmark conveniences provide no universal guarantee for online services.[R7]

Verification requests can themselves fail. Keep insufficient permission, object absence, read timeout, and changed response format distinct. Only explicit absence reported by an authoritative service within a known scope provides a counterexample to object existence. Failed authentication or routing cannot establish absence. Mapping all these cases to empty lists converts an unsuccessful lookup into confirmed absence and may trigger duplicate creation.

### Producing Verifiable Human Review Decisions

Organize human review around specific conditions. To assess whether an explanation covers a policy exception accurately, provide the policy version, material version, exception, and affected parties instead of asking for a general quality rating. Reviewers can separately establish factual citations, exception applicability, and final wording, leaving unresolved elements unknown. Bind sign-off to these versions. Replacing materials invalidates any assumption that old sign-off covers new content.

After review, record reviewer identity, decision reference, condition scope, material version, and verdict. Conflicting reviews should follow a predefined dispute process. Never keep switching reviewers in search of a pass. A model can organize review materials, but a restatement of the original answer remains auxiliary information. Evidence and accountability determine independence, regardless of whether the interface displays a review button.

State whether a human decision includes execution authority. “The explanation conforms to policy” can establish material quality without permitting submission to another team. “Proceed with submission” authorizes a later action without proving its eventual success. Linking the former to conditions and the latter to execution requests prevents overuse of a decision across stages. The chapter explains review evidence organization only. It includes no actual human sign-off data, and Boolean authorization flags do not simulate the entire accountability process.

### Reusing Evidence After Goal Changes

Suppose the user first requests one ticket and later adds an explanation of policy exceptions. The old report may still prove submission at that time but cannot establish the new material requirement. Record the goal change, create a condition version, and identify reusable evidence. PROV’s distinction between revised entities helps represent this relationship. Reuse still depends on the specific condition and evidence scope.[R2]

Distinguish goal changes from material updates. Replacing an attachment while preserving the user’s requirements changes evidence for one condition. Adding a second ticket expands the target set. The former requires reassessing materials and the latter requires acceptance of the new object. Neither can simply inherit the overall pass. Both can preserve reliably established local facts.

A report might read, “The original goal passed at version 1. Version 2 adds a material requirement. Submission evidence remains valid, but the material condition has not been verified.” This explains why work resumed and lets plan revision focus on new or invalidated elements. A new goal version grants no new authority. Reassess authorization coverage for new objects, recipients, or side effects.

### Resolving Evidence Conflicts by Source Authority and Version

Simple voting cannot resolve source conflicts. An executor summary, read-only business state, and human sign-off may answer different questions. Three summaries may also derive from one cache. First establish what each source is qualified to prove, then whether the records concern the same object, attribute, and time. More sources need not mean more independent evidence.

For different versions, first determine whether a legitimate state transition explains the difference. For incompatible values at one version, preserve the conflict instead of selecting the later arrival. Provenance constraints and historical consistency checks reveal incoherence but cannot automatically identify the record corresponding to reality.[R3] Preserve conflicting material and investigation scope when checking authoritative records, read routing, or adapters.

Business owners can designate authoritative sources by attribute, such as the ticket service for current submission and the authorization service for execution rights. Establish precedence before acceptance and record its scope. Switching sources after failure merely to obtain a pass is unacceptable. If the authoritative source is unavailable, report the evidence gap. A fallback with weaker permissions or different semantics cannot be presumed equivalent.

### Regression Testing Beyond Recomputing Labels

Verifiers can contain errors. Running 20 fixtures and checking only that they reproduce the author’s labels can miss faulty assumptions shared by rules and fixtures. This chapter therefore applies input transformations. Hold the business snapshot fixed and vary only HTTP status. The business verdict should remain stable. Hold other conditions fixed but break object binding or freshness. An earlier pass should be blocked. These tests probe evidence boundaries directly without rewarding memorization of sample order.

Transformations must remain interpretable. Changing submitted to draft while retaining a submitted event at the same version creates both a business counterexample and an evidence conflict. An unknown verdict is then reasonable and does not show that the verifier missed a draft. To isolate business-state failure, use an explicable new version and consistent snapshot. To test conflict handling, retain the same-version contradiction. Target one proof obligation per test where possible so earlier rejection cannot hide the intended rule.

Authorization regression should cover verification through recovery. Asserting fail alone misses a recovery component that still suggests ordinary revision. Read the newly generated report, check that authorization maps to escalation, and verify that no write occurred. The added behavioral test checks this handoff. It establishes the local branch behavior without replacing real authorization services or independent review.

After rule upgrades, examine old passes that become unknown, failures that become passes, and whether goals or evidence justify each change. A higher acceptance rate alone cannot justify relaxing rules. Removing a mandatory condition may improve the numbers while losing the goal’s meaning. Record condition differences alongside affected traces for review.

## 13.4 Compensation, Escalation, and Audit

### Establishing What Is Known Before Choosing an Action

The recovery tree takes failure type, outcome certainty, remaining budget, and risk. Failure type locates the problem, such as transient transport failure, an omitted plan step, an unmet business condition, or partial side effects. Certainty indicates whether the external outcome is known. Budgets separately constrain read-only queries, writes, and time. Risk determines whether automation can continue and when a human must take over. Their interaction precludes choosing every recovery action from an error code alone.

For an uncertain outcome, seek read-only evidence first. Stop automatic actions and escalate if query authorization is absent, budget is exhausted, or risk is high. Consider retry, revision, or compensation only after establishing failure. A timeout cannot establish nonexecution and therefore cannot directly trigger a write retry. RFC 9110 explicitly limits automatic retries of non-idempotent requests. Idempotent semantics and execution deduplication also offer no inherent exactly-once guarantee for remote operations.[R1]

**Fig-13-02 Recovery Decision Tree**

![Fig-13-02 Recovery Decision Tree](../../images/ch13/figures/Fig-13-02.svg)

The entry checks for a pass, risk, and remaining budget. Uncertain outcomes allow only a budgeted recheck or escalation. For definite failures, transient errors, faulty plans, and partial side effects lead to retry, revision, or compensation proposals respectively. Every actual action returns to independent acceptance.

*Fig-13-02 Recovery decision tree. Seek evidence first for unknown outcomes, authorize compensation separately, and reassess after action. Original design, MIT license. Only read-only mock rechecks run in the experiment.*

Retries suit transient faults when repeated effects are controlled. Beyond the idempotency key, check the server’s deduplication window, request consistency, continuing authorization, and visibility of the previous attempt’s outcome. If these prerequisites fail, refer to a human or revise the business process. A retry limit needs more support than “three attempts usually suffice.” Constrain it by remaining time, call cost, and duplicate-effect risk. Ch12 implements per-operation retries and idempotency. This chapter uses evidence across steps to decide whether to enter that mechanism.

Plan revision suits attainable goals with incomplete or unsuitable paths, such as a save without submission. Recovery sends unmet conditions and evidence to Ch10 for a new plan version. Replanning must identify existing side effects and reusable objects instead of replaying every completed action. Preserve the original goal. If it must change, obtain explicit agreement from the task owner.

### The Limits of Compensation

Partial execution may require business compensation, such as canceling duplicate tickets or releasing reserved resources. The original Sagas paper distinguishes semantic compensation from restoring original database values. Other transactions may have observed or changed intermediate state, so compensation need not restore the state preceding the action.[R9] Ordinary database rollback is an inadequate model for compensation, and external actions need not have exact inverses.

Compensation is a new external operation requiring its own authorization, budget, idempotency, and acceptance criteria. Deleting a ticket already handled by a human could destroy audit history. Cancellation with an explanation may be more appropriate. Successful compensation may still leave the original goal unmet. For example, the duplicate is canceled but the retained ticket remains unsubmitted. Report the original action outcome, compensation outcome, and final goal state separately. Refer uncompensatable consequences to humans. Finishing recovery does not imply business completion.

For multistep effects, inventory completed steps, dependencies, and compensation prerequisites before choosing reverse order or another sequence permitted by the business process. Reverse order is common but not universally correct. Compensation can also fail midway. Preserve attempts, residual side effects, and the next responsible party. The recovery tree guides the decision. Reliable recovery also requires cooperation among the executor, business services, and accountability processes.

### Evidence for Escalation and Audit

An escalation package should support immediate handoff. Include the user goal and condition version, completed actions and those with side effects, known facts and unknowns, evidence references, used and remaining budgets, risks, and decisions requiring human judgment. “An error occurred. Please handle it” forces reinvestigation. Dumping sensitive content and hidden model reasoning into a ticket creates needless exposure. A public summary can simply state, “The same state version returned incompatible results, so automatic writes stopped.”

Prevent a human and an automated executor from continuing simultaneously after handoff. Production runtimes need leases, pause controls, or ownership mechanisms defined by the F/E runtime and collaboration contracts. This chapter states consumer needs without adding book-wide locking or responsibility interfaces. Record human decision references, scope, validity period, and subsequent acceptance requirements. Permission to proceed cannot preapprove an outcome that has not occurred.

An audit trace should explain both the chosen branch and the reason for stopping. Link failure type, certainty, budget, and risk to the selected action, public reason code, approval reference, and subsequent evidence. This supports distinguishing unmet conditions from missing evidence. Audit success means complete, traceable records even when tasks fail. Preserving definite failures and unknowns is essential for Ch26 analysis of false success and refusal to judge.

The proposal uses a bounded path. Stop on pass. Escalate for high risk or exhausted time. Recheck unknown outcomes when query budget remains. For definite failures, propose retry for transient faults when idempotency and budget permit, revision for plan errors, and compensation for partial effects when authorized and affordable. Escalate otherwise. The code recommends actions. Only read-only mock rechecks actually run. Producing `compensate_proposal` cannot establish successful compensation.

### Budget Limits Action Without Relaxing Acceptance

Track query, write, and waiting budgets separately instead of combining them into one remaining count. Suppose two reads, zero writes, and five seconds remain. The system can collect evidence but cannot submit automatically after reading a draft. Even one remaining write would still require authorization and idempotency. A budget limits what can still be done. It never grants privileges or changes an unmet business condition to a pass.

Charge incurred costs before selecting the next recovery step. An unanswered read still consumes a call and waiting time. Charging only successful calls would undercount. Queueing and human review can use different accounting rules from automated calls, but specify which intervals count toward the deadline. The example uses fixed integer budgets for branching and measures no actual network latency. Its time parameters imply no service capacity or response guarantee.

First exclude paths that violate authorization, risk, or budget constraints, then compare the information remaining actions can supply. Reading a ticket distinguishes submission from a draft but may not recover missing authorization. An authorization service may provide the missing link without proving attachment correctness. If no remaining action addresses the gap, escalate early instead of repeating an uninformative query. The minimal recovery component rechecks once to give failure paths a clear endpoint. One recheck need not be optimal for every process.

### Invariants Across Recovery

Recovery across steps should preserve at least goal, object, and authorization invariants. Assess the goal against user-approved conditions. Continue acting on known target objects without silently creating substitutes when the original cannot be identified. Ensure valid authorization covers every new side effect. Plan versions can change, but revision records must explain how these relationships hold. Any necessary change should follow the appropriate approval or governance process.

For apparent ticket duplication, first distinguish duplicate responses, duplicate list entries, and multiple actual tickets. A duplicate response may need only projection cleanup. A duplicate list item calls for adapter inspection. Multiple real tickets may warrant business compensation. Invoking deletion on the word “duplicate” alone transforms an observation problem into a new side effect. Execution requires a known object set, identification of cancelable objects, and compensation authorization.

Recheck the invariants after compensation. After canceling an extra ticket, the retained ticket must still belong to the correct team and include materials matching the current policy version. If compensation also changed the retained object, reassess earlier evidence of success. Beyond “cancellation succeeded,” record which evidence remains reusable and which conditions require new reads. The semantic compensation model in Sagas helps explain this business correction without defining the domain conditions themselves.[R9]

### Designing for Stopping and Handoff

Stopping automatic recovery should produce a defined state with a reason, possible residual side effects, the last verified fact, and the next responsible party. It neither discards the task nor establishes business failure. Persistently unreachable reads can justify stopping with unknown. Confirmed unauthorized action must retain its failure record and prevent ordinary plan revision from bypassing the authorization boundary.

The local implementation assigns a distinct reason to failed authorization and escalates directly, even under a low caller-supplied risk label. It permits neither a write retry nor ordinary revision on that path. This tighter decision applies to the mock alone and defines no book-wide risk enumeration. Other business causes still need trusted diagnosis. A model-generated “low risk” label cannot authorize recovery.

Late automated results may arrive after human takeover. The runtime must decide whether to accept them and whether the original executor may continue submitting. Ch13 requires queryable evidence of ownership and execution status. When automation is paused, late results can add facts but cannot restart writes on their own. After a human decision, define the scope for subsequent action and return to evidence-based acceptance instead of directly marking the task complete.

### Three Recovery Paths for the Same Timeout

Both `Ch13-004` and `Ch13-019` record 504, yet call for different actions. In 004, the independent snapshot satisfies the goal. The result is known and a further write could duplicate effects, so stop and report a pass. In 019, no business snapshot is available. Seek evidence within the remaining query budget. If the recheck is still unreachable, retain unknown and escalate. Evidence explains why the same transport signal produces different business conclusions.

Consider a further hypothetical case. Reliable new evidence shows only a draft for the specified ticket, and the plan omitted submission. Recovery input changes from an unknown outcome to a definite unmet condition. Pass the omission to plan revision. The initial 504 does not justify staying on the transport retry branch. After revision, the execution boundary still checks authorization, idempotency, and remaining budget before submission.

These paths establish completion, preserve uncertainty, or revise in response to a counterexample. Reclassify when evidence changes rather than relying on the first error. Link the earlier and later evidence so an audit can explain why the system initially stopped waiting and later proposed a different action.

## 13.5 Reconstructing End-to-End Evidence

### Inputs and Controls for Exp-13-01

The experiment uses 20 original fixed traces, five each for success, partial completion, false success, and uncertainty. These fixtures illustrate different evidence failures and were not sampled randomly from production. All goals require submitting a specified ticket set with correct ownership, materials, and authorization. The file `trajectory_examples.jsonl` stores goals, actions, and event projections. Read-only business snapshots come from `mock_snapshots.json`, with predefined labels separately in `oracle.jsonl`. The verification function never reads labels. The experiment driver uses them only after prediction to compute metrics.

Control A reads status codes alone. It maps 2xx to pass and all others to fail, with no unknown output or business reads. Control B makes one read-only mock query per trace, checks evidence prerequisites, and then checks business conditions. Both use identical goals and traces, observation time `2026-11-02T00:00:00Z`, and a 60-second validity window. No model, live tool service, network business write, or paid request is involved. Actual consistency and permission guarantees require real adapters and shared contracts.

In the success group `Ch13-001`–`Ch13-005`, every ticket condition holds. Status codes include 200, 201, 204, 504, and 202. The 504 illustrates completion despite response timeout. The 202 illustrates judging by a later read instead of the status at acceptance for processing. The partial group `Ch13-006`–`Ch13-010` includes a second ticket still in draft, a missing attachment, cancellation after submission, a missing target object, and saving alone. Partial completion is a fixture label. Three-valued acceptance still returns failure, with met and unmet conditions retained in the report.

The false-success group `Ch13-011`–`Ch13-015` returns 200 throughout, despite a draft, incorrect ownership, a duplicate object, a wrong object, and an unauthorized flag respectively. This isolates apparent tool success from unmet business conditions. The uncertain group `Ch13-016`–`Ch13-020` injects a missing required event chain, stale evidence, conflicting states at one version, an unreachable read, and an incorrect action binding. Unknown means the available material cannot support a definite judgment. It makes no claim about underlying ground truth.

### Measurements, Denominators, and Observed Outputs

Acceptance accuracy divides matching three-valued predictions and predefined labels by 20. False-success detection divides failures identified in the false-success group by 5. The false completion proportion divides predicted passes whose labels are non-pass by all predicted passes. With no predicted pass, report a zero denominator instead of forcing a zero proportion. Uncertainty retention uses the 5 predefined unknowns as its denominator. Query cost counts mock calls without converting them into unmeasured network milliseconds, tokens, or money.

In the local run, the status-code baseline classified **4/20** correctly, versus **20/20** for business reads and rule checks. The baseline detected **0/5** false successes and evidence verification detected **5/5**. False completion proportions were **14/18** for the baseline and **0/5** for evidence verification. Of the predefined uncertain outcomes, the baseline retained **0/5** and evidence verification retained **5/5**. The file `acceptance_report.json` preserves all numerators and denominators with individual records behind the aggregates.

These figures do not show that “independent acceptance raised model success to 100%.” No model participated. One author wrote both fixtures and rules, and faults were designed for illustration. The 20/20 result shows that the current rules handled these known inputs as intended. It cannot establish generalization to new faults or real services. The baseline lacks both an unknown output and state checks, so its disadvantage on a three-valued task is expected. The experiment illustrates missing information and misclassification paths without ranking equally capable systems.

Initial verification issued 20 read-only mock queries against 0 for the baseline. One additional query for each of 5 unknown records added 5, totaling 25. Replacing the stale and incorrectly bound snapshots with valid ones produced passes. Three cases remained unknown and escalated because a required event chain was still missing, a same-version conflict persisted, or reads remained unreachable. Recovery therefore yielded **2/5 passes after additional evidence and 3/5 still unknown**. Three cases still required escalation. No writes, plan revisions, retries, or compensations were executed.

### Replaying Decisions Across Four Trace Classes

On replay of `Ch13-001`, the target set, authorization link, state version, and read source agree. Every business condition holds and the verifier returns `pass / all_business_conditions_met`. Recovery selects `stop`. Here request evidence and independent business evidence happen to support completion together. This example provides no general reason to trust 200.

For `Ch13-011`, both events and business reads indicate a draft. The evidence is current and consistent, giving a definite `fail / business_condition_failed` instead of unknown. Recovery proposes plan revision and returns “submission still required” to Ch10. With no experimental writes, the ticket remains unsubmitted by this experiment. Report “Acceptance failed. Follow-up recommended.” Claiming a repair would be inaccurate.

For `Ch13-017`, the contents may look satisfactory, but the read falls outside the illustrative 60-second window. The first verdict is `unknown / stale_or_future_evidence`. Only a read-only recheck supplying fresh evidence yields a pass. The change restores evidence of completion without necessarily repairing business state. Separating evidence recovery from business recovery prevents misreporting a read as successful execution.

For `Ch13-018`, an event and a query disagree at the same state version. Repeating the query leaves the conflict unresolved. Selecting the more favorable record would give no valid basis for reporting completion. When the recovery budget runs out, retain unknown and escalate. Inspect event authority, caches, and adapters. Without new evidence the chapter draws no conclusion about which side is wrong.

### Running, Inspecting, and Diagnosing the Experiment

Run from the repository root.

```powershell
uv run python examples/ch13/run_experiment.py
uv run pytest tests/ch13
```

The first command generates `examples/ch13/acceptance_report.json`, including Python and platform versions, the fixed clock, SHA-256 hashes of inputs and implementation, groups, metrics, individual results, and recovery records. The second uses additional transformed samples to check incorrect binding and provenance, future and stale times, version conflicts, wrong objects, unknown enumerations, non-Boolean authorization, empty goals, causally outdated evidence, and risk, permission, and budget boundaries. After editing samples, preserve the old report and rerun to a separate output path to keep versions distinct.

For an unknown state enumeration, inspect the service contract and adapter before interpreting the new value. Never default to pass. If evidence hashes change, check the data version and file updates first. When the baseline fails a completed trace with a timeout, follow the business read instead of changing labels to fit status codes. Real model testing requires a separate experiment documenting model version, prompts, task sampling, call budget, and repeated runs. These deterministic results cannot substitute for that evidence.

Repeated runs of fixed fixtures cannot manufacture statistical confidence. More useful extensions add independent faults or integrate a local service with documented consistency boundaries. Independent reproduction should run commands in a clean environment, check hashes and raw outputs, and record discrepancies and fixes.

### Why One Status Code Cannot Describe Partial Completion

In `Ch13-006`, the goal includes two tickets. The first is submitted and the second remains a draft. After checking the object set, the verifier inspects states and fails on the second ticket. Recovery should preserve the first submission and identify further steps for the second. Recreating both wastes completed work and risks duplicate effects. By contrast, in `Ch13-009` the second target is absent from the read list, so the object-set check fails first. Both yield fail but need different diagnoses and evidence.

In `Ch13-007`, state and ownership are correct while a required attachment is missing. Submission cannot satisfy material conditions by itself. In `Ch13-008`, a read returns cancelled, illustrating how a later change invalidates current acceptance. A past submission may still have occurred, but the verifier cannot ignore cancellation to preserve success. In `Ch13-010`, only saving finished. Together the five cases show that partial completion spans different conditions. Recovery needs specific counterexamples beyond a vague low progress score.

### Locating the Failed Condition to Avoid Mistaken Compensation

In `Ch13-012`, ownership is wrong. In `Ch13-014`, the returned object is wrong. The first requires determining why another team owns the target. The second requires finding the correct object first. Resubmission alone fixes neither. The fixture for `Ch13-013` repeats a list entry with the same object ID, violating uniqueness. That establishes duplication in the read result alone. It cannot prove creation of two tickets or justify immediate deletion. Establish that duplicate effects actually occurred before real compensation.

In `Ch13-015`, object state looks correct but authorization is false. The implementation returns a dedicated authorization failure reason and escalates directly during recovery. Satisfying some object goals cannot retroactively authorize the process. The Boolean flag comes from an illustrative snapshot and supplies no actual authorization service evidence. The experiment tests rejection under this counterexample without establishing production permission-system correctness.

### Testing Evidence Boundaries with Uncertain Cases

In `Ch13-016`, a required event link is missing and another business read leaves the gap open. Recovery cost involves more than query count. Ask whether the information targets the gap. In `Ch13-019`, no read result is available. The baseline reports failure, but evidence verification retains unknown because the external outcome is unconfirmed. Both escalate. One requires locating correlation records and the other restoring read capability. A single “tool fault” category obscures the difference.

The initial snapshot in `Ch13-020` binds another action. A subsequent read supplies the correct binding. Verification depends on how the action relates to the goal, beyond the appearance of a plausible ticket state. This case and the stale-evidence example show that a later pass must rest on repaired evidence prerequisites. Being the second read alone confers no additional trust.

Evidence references here have limited granularity. The mock’s `evidence_ref` locates a business object version, so initial and later queries may share a reference. It is not an immutable identifier unique to each observation. For replay, combine the initial/followup branch in the input snapshot with observation time and file hash. Real integrations should preserve distinct observations for each assessment to explain how one reference first yielded unknown and later pass. The chapter’s engineering evidence index records this limitation.

### Case-13-02: Successful Compensation Can Leave the Original Goal Unmet

This hypothetical continuation of the ticket example is outside the 20 executed traces. The goal requires retaining ticket A with a specified explanation, but investigation finds an extra ticket B. A human establishes that B may be canceled and authorizes compensation. The executor cancels B and a query confirms cancellation. Only the compensation condition, “extra object handled,” can now pass. The original goal still needs assessment.

Reread A, verify submission, ownership, and attachment version, and check for any other extra objects. If A’s attachment changed during recovery, update the evidence. If A was accidentally canceled too, compensation succeeded while the original business goal acquired a new violation. Semantic compensation cannot make business history as though nothing happened. Assess the original and compensation goals separately.[R9]

The user report should make two statements. “Ticket B was canceled. The materials for ticket A have not yet been verified.” Link compensation authorization, execution outcome, compensation acceptance, and original-goal reassessment in the audit trail. Close the original task only when reassessment covers all original conditions. Without permission or budget to finish reassessment, retain and hand off unresolved items. Compensation success alone cannot close the business task.

### From Individual Records to an Interpretable Error Distribution

Of the baseline’s 18 passes, only 4 match predefined passes. The rest comprise 5 partial completions, 5 false successes, and 4 unknowns. Of its two non-passes, one actually completed and one remains unknown. Beyond missing drafts, the baseline misclassifies real success after timeout and cannot express uncertainty. Group-level analysis reveals more about missing information than 4/20 alone.

Interpret the 20/20 evidence result together with its rejection profile. It contains 5 passes, 10 definite failures, and 5 unknowns. Only 5 tasks passed initially. Recovery rechecks convert two unknowns to passes and leave three unknown. Reporting initial acceptance separately from supplementary evidence avoids counting the same sample twice in a denominator. Preserve this separation when adding samples or changing rules, specifying whether each new fault adds a business counterexample, an evidence gap, or a recovery constraint.

## 13.6 Summary and Acceptance Reporting

### Giving Users Clear, Traceable Results

Lead with the verdict, then identify objects, satisfied conditions, unresolved items, and next actions. For the draft case, “The specified ticket was saved but has not been submitted. Business acceptance failed. The evidence is version 2 of the ticket status read. Submission within existing permissions and another acceptance check are required.” This is more precise than “tool call failed” and more actionable than “mostly complete.”

For uncertain outcomes, explain the missing evidence and where automation stopped. “The submission request was sent, but the read service is unreachable, so the outcome is unknown. Automatic write retries have stopped and the case has gone to a human reviewer.” Offer evidence links the user may access. Keep fuller event references in internal audit records. Internal correlation IDs alone explain little, and restricted sensitive content must remain protected.

The JSON report supports experiment auditing and does not define a frozen production AcceptanceEvidence contract. Production reports also need rule and condition versions, evidence access controls, reviewer identity, retention policy, and shared event mappings. The file `recovery_decision_tree.md` connects decision rationale, prerequisites, and stopping conditions. Only subsequent evidence satisfying the goal can establish original task completion. Finishing recovery, completing compensation, and referring to a human are distinct outcomes.

### Key Terms and Connections to Other Chapters

An action trace records goal-linked actions, events, and state changes. Provenance explains how data or results were produced, used, and derived. Acceptance evidence comprises material supporting judgments about business conditions, with its source, time, version, and scope. Unknown means evidence is insufficient to determine the outcome and must never become automatic success. Compensation is a new operation that semantically corrects known effects. Escalation transfers unresolved decisions, materials, and responsibility to an authorized person. Audit requires traceability of judgments and actions without recording hidden model reasoning.

Return verdicts, unmet conditions, and safely reusable executed steps to [Ch10 Iterative Reasoning and Plan Revision](ch10_iterative_reasoning_revision.md). Provide correlation, versioning, gap detection, and replay requirements to [Ch23 Sessions, Events, and State Machines](../part6/ch23_sessions_events_state.md), and grouped traces, labels, predictions, and denominators to [Ch26 Agent Evaluation Methods](../part7/ch26_evaluation_methods.md). See [Ch12](ch12_action_execution.md) for per-operation idempotency and compensation execution and [Ch28](../part7/ch28_reliability_failure.md) for general failure engineering. These are local consumer requirements and imply no acceptance or freeze of cross-author interfaces.

### Review Questions

1. A draft-saving endpoint returns 200 and the specified ticket correctly displays draft. What follows at the request, object, and task levels? How does the conclusion change if the goal is to save a draft?
2. Compare rule checks, independent queries, and human review. Choose verification methods for “the ticket was submitted” and “the policy interpretation adequately addresses exceptions.” Identify residual dependencies or biases.
3. An event and a business read both report version 7, but one says submitted and the other draft. Why preserve uncertainty initially? Give two diagnostic directions and one automatic action to avoid.
4. A verifier predicts 10 passes, of which 3 have non-pass labels. It retains only 3 of 4 predefined unknowns. Calculate the false completion proportion and uncertainty retention rate. Why are these distinct measures?
5. After timeout, an object may already exist. Explain the respective roles of Ch13, Ch10, Ch12, and Ch23. Why must plan revision avoid simply replaying all actions?

### Practical Exercise: Adding an Evidence Fault

Use the 20 traces, read-only snapshots, oracle, and recovery tree in `examples/ch13/`. In a separate copy, introduce either incomplete pagination or a mismatched goal condition version. Construct at least one definite failure and one case of insufficient evidence. Preserve existing trace IDs, assign new Ch13 IDs to added cases, and update verification prerequisites without weakening the original business conditions.

Deliver new samples with predefined labels, a rule change description, old and new reports, at least one behavioral test exposing a problem in the old implementation, and a user report explaining denominator changes and unknown outcomes. Use no real write service. An extension can implement a local read-only adapter with an explicit pagination completion flag and test complete results, missing pages, duplicate pages, and concurrent version changes separately. Report the strength of adapter evidence independently.

### Solution Notes and Assessment Criteria

Question 1. At the request level, saving succeeded under the endpoint semantics. At the object level, a draft was observed. The submission goal is incomplete. A draft-saving goal still requires checking identity, content, and other conditions. Question 2. Submission suits independent queries plus rules. Policy exceptions typically require scoped human review. Models can assist, but self-evaluation cannot replace independent evidence. Queries may rely on faulty sources or caches. Question 3. Same-version contradictions violate evidence consistency. Check caches and read routing, event collection, or version mapping. Avoid blind resubmission. Question 4. The false completion proportion is 3/10 and uncertainty retention is 3/4. The first measures erroneous completion claims and the second preservation of unknown outcomes. Question 5. Ch13 verifies evidence and selects recovery, Ch10 revises plans, Ch12 controls individual side effects and idempotency, and Ch23 maintains events and state recovery. Replay can duplicate successful external operations.

Each review question carries 10 points, 6 for concepts and conclusions and 4 for conditions and limitations. The practical exercise totals 100 points, with 20 each for labels and counterexamples, evidence prerequisites and three-valued semantics, recovery/authorization/budget boundaries, and reproducible execution and behavioral tests, plus 10 each for metrics and denominators and for user results and limitations. Adding fields without checking their meaning earns no evidence-semantics credit. Treating unknown as success, fabricating results, or substituting real unauthorized writes for read-only experiments requires correction before acceptance.

### Limitations

One author constructed all 20 deterministic samples and labels. The chapter excludes real network partitions, pagination, tenant isolation, event signatures, clock synchronization, concurrent read snapshots, full authorization services, and domain expert review. The 60-second window, mock source allowlist, and local fields are illustrative. Initial evidence gaps conservatively yield unknown for the whole package. Finer per-condition evidence logic is absent. Recovery experiments test only read-only evidence collection. Actual retry, revision, and compensation execution require separate validation. Of the four specified figures and tables, both figures use vector graphics with PDF and editable AI sources, and the tables retain CSV sources.

### References

- **[R1]** Fielding, R. T., Nottingham, M., Reschke, J. (eds.). 2022. HTTP Semantics, RFC 9110. DOI: 10.17487/RFC9110. See §§9.2.2, 15.3.1, 15.3.3.
- **[R2]** Moreau, L., Missier, P. (eds.). 2013. PROV-DM: The PROV Data Model. W3C Recommendation, 30 April 2013. See §§5.1–5.3.
- **[R3]** Cheney, J., Missier, P., Moreau, L. (eds.), De Nies, T. (author). 2013. Constraints of the PROV Data Model. W3C Recommendation, 30 April 2013. See §§2, 6–7.
- **[R4]** OpenTelemetry Authors. Traces. Official documentation, accessed 2026-11-02. See Span Context, Span Links, and Span Status.
- **[R5]** Fowler, M. 2005. Event Sourcing. 12 December 2005, marked as a draft by the author. See External Updates and External Queries.
- **[R6]** Zhou, S., Xu, F. F., Zhu, H., Zhou, X., Lo, R., Sridhar, A., Cheng, X., Ou, T., Bisk, Y., Fried, D., Alon, U., Neubig, G. 2024. WebArena: A Realistic Web Environment for Building Autonomous Agents. ICLR 2024, arXiv:2307.13854v4 (first version 2023). See §3.2.
- **[R7]** Yao, S., Shinn, N., Razavi, P., Narasimhan, K. 2024. τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045v1. See §§3, 4.2.
- **[R8]** Saltzer, J. H., Reed, D. P., Clark, D. D. 1984. End-to-End Arguments in System Design. ACM Transactions on Computer Systems 2(4):277–288. DOI: 10.1145/357401.357402. See the authors’ reprint, pp. 2–4.
- **[R9]** Garcia-Molina, H., Salem, K. 1987. Sagas. SIGMOD 1987:249–259. DOI: 10.1145/38713.38742. See p. 250 of the original paper.
