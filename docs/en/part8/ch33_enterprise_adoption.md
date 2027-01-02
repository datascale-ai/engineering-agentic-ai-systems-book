# Chapter 33: Enterprise Agent Systems and Practice Adoption

**Author:** Ke Wang

## Abstract

Enterprise adoption redistributes labor, cost and decision rights. This chapter examines knowledge, service and process applications through workflow boundaries and incremental cost, including identity, approval, audit and exit. A two-department model compares existing practice, advisory assistance and action after approval to identify conditions for expansion.

## Keywords

Enterprise integration · Delegated authorization · Human-agent collaboration · Change management · Total cost of ownership · Pilot acceptance

## 33.1 Organizational adoption and economies of scale

### 33.1.1 Process boundaries and displaced work

The unit of evaluation can be an operation, a complete business object or a department. Automated drafting can accelerate entry yet lengthen processing if downstream staff must verify every source. Adoption analysis follows a cohort from request to resolution, including withdrawal, rework and appeals. Counting only uncomplicated completions omits costly paths.

In enterprise workflows, an agent rarely eliminates work outright; more often it shifts effort from one role to another. Cutting an applicant's time to draft a travel or expense explanation from 8 minutes to 3 minutes saves 5 minutes on the surface. If the draft omits a cost-center justification or cites an inapplicable clause, the reviewer spends an extra 6 minutes checking source rules and returning the request for correction, raising total labor across the workflow.

Processing time and waiting time can move in opposite directions. Central review can reduce specialist labor per case while batching increases delay. When small time savings are spread across several roles, the organization may be unable to turn them into additional capacity at the bottleneck. Labor estimates should identify the affected roles and whether they constrain throughput.

Consider a constructed staffing breakdown. Suppose 20 general employees each submit 2 requests per day under the baseline process, and an assistant trims 6 minutes of form entry per person per day, totaling 120 minutes across the group. Those 120 minutes remain fragmented across 20 brief intervals and do not free a full-time specialist to clear ticket backlogs. By contrast, if clause verification adds 2 minutes per request to the sole supervising reviewer, 40 daily requests add 80 minutes to the bottleneck role, compressing review headroom and raising the risk of queue delays.

A narrow evaluation scope also invites local optimization. When a department tracks only average drafting duration, the project team faces pressure to loosen validation checks for faster output, pushing error recovery onto the service desk or finance reviewers. Maintaining an end-to-end ledger keyed by business object and recording every minute from initial lookup and draft submission through approval returns to final filing or cancellation separates genuine net savings from hidden work displacement.

### 33.1.2 Fixed investment and break-even volume

Suppose monthly maintenance adds 6,000 currency units. Each eligible case saves five units while extra review and expected rework consume three. With equivalent quality and constant unit costs, 3,000 cases per month cover the investment. If review costs in another department erase the unit saving, higher volume cannot recover the investment.

To express this relationship generally, let $F$ denote incremental monthly fixed spending, $s_0$ the unit labor value saved in upstream handling for each eligible object, and $c_{\text{add}}$ the incremental unit cost of additional review and expected rework, so that net unit saving is $\Delta c = s_0 - c_{\text{add}}$. Whenever $\Delta c > 0$, the minimum integer monthly volume required to recover the fixed investment satisfies

$$
N^* = \left\lceil \frac{F}{\Delta c} \right\rceil.
\tag{33.1}
$$

Equation (33.1) defines an operational stop boundary. When extra review and rework exactly offset upstream savings so that $\Delta c = 0$, monthly loss stays fixed at $F$ regardless of volume; when $\Delta c < 0$, no break-even point exists and losses grow linearly with request volume. Early pilots often focus on reducing per-call model fees while overlooking how manual verification time erodes $\Delta c$.

Expansion often incurs step costs. A new data domain may require separate integration and audit. A saturated approval queue may require additional staff. The second department’s decision depends on incremental cost, excluding sunk common investment while accounting for the real cost of reusing platform capabilities.

A constructed example shows how step costs alter the economics of expansion. Suppose an existing platform carries 6,000 currency units in monthly fixed cost, yields a net saving of 5 units per case, and supports up to 1,200 requests per month under one reviewer, breaking even at 1,200 cases.

Adding a second department lifts volume to 1,500 cases and requires a new data-domain integration plus part-time review staffing costing 4,000 additional fixed units while expanding monthly review capacity to 2,400 cases, raising total fixed spending to 10,000 units. At 1,500 cases, gross savings reach 7,500 units, producing a monthly loss of 2,500 units until volume climbs to 2,000 cases within the expanded capacity tier.

Pilot savings depend on the comparator. Suppose mean handling time in department A falls from 30 to 22 minutes. In department B, without the agent, it falls from 28 to 23. A alone suggests an eight-minute saving. Under parallel trends without adoption, B’s five-minute reduction estimates the common change, leaving three minutes. Using this estimate increases the volume needed to recover fixed costs.

Let $\bar{Y}_{A,0}$ and $\bar{Y}_{A,1}$ denote mean handling times in department A before and after rollout, and let $\bar{Y}_{B,0}$ and $\bar{Y}_{B,1}$ denote the corresponding means in department B. The difference-in-differences estimator is

$$
\widehat{\tau}_{\text{DiD}} = \bigl(\bar{Y}_{A,1} - \bar{Y}_{A,0}\bigr) - \bigl(\bar{Y}_{B,1} - \bar{Y}_{B,0}\bigr).
\tag{33.2}
$$

Substituting the example values yields $\widehat{\tau}_{\text{DiD}} = (22 - 30) - (23 - 28) = -3$ minutes. Suppose incremental fixed cost is 6,000 currency units, the hourly labor rate is 120 units (2 units per minute), and review and rework are already captured in the observed handling times. A naive 8-minute saving in department A implies 16 units saved per case and a break-even volume of 375 cases per month. Replacing that figure with the trend-adjusted 3-minute estimate lowers unit savings to 6 units and raises break-even volume to 1,000 cases, about 2.67 times the unadjusted figure.

The causal interpretation requires that, without adoption, mean handling time in A would have changed by the same amount as in B. It also requires comparable tasks over time and no effect of A’s adoption on B [6](#ref-33-6). If A simplifies its forms at rollout, the estimate mixes two interventions. If B borrows A’s templates, its own times may already reflect the new system. With one department in each group, more cases improve the precision of the group means but supply no additional independent rollout sites.

Pre-adoption trends can cast doubt on parallel trends but cannot establish the unobserved trajectory. A sensitivity calculation is useful here. If A would have improved by one more minute than B even without the agent, only two minutes of the observed difference remain attributable to the pilot under that assumption. At two units per minute, the implied break-even volume rises to $6{,}000/(2\times2)=1{,}500$ cases a month, provided fixed costs and review capacity stay unchanged.

### 33.1.3 A popular pilot meets a second department

**Case ID** `Case-33-01`

The fictional company Galaxy Services pilots a policy assistant in Department A. It retrieves expense rules and drafts requests. An administrator familiar with company policy checks each draft and creates the ticket. Users find information faster, so the project team copies the system to Department B.

B's employees cannot see A's exception attachments, and B assigns approval to a different role. A's administrator also performs corrections that the documented process omits. After replication, the assistant retrieves every attachment under a shared service account. B's manager keeps returning inapplicable requests, and manual review grows. Users still like the interaction, but the organization misses the expected savings.

At first glance, the model in this constructed example appears to have missed the differences between departments. The underlying differences concern data domains, approval chains, and hidden labor. Prompts and interfaces are easy to copy. The conditions under which they work, and the responsibilities they rely on, have to be modeled again. In the cross-departmental service shown in Fig. 33.1, the assistant prepares the material while a designated person retains responsibility for sign-off.

![Departments A and B keep separate files around a shared service desk. The assistant prepares the request, and a person approves it and owns the decision.](../../images/ch33/fig-33-01-enterprise-office-scene-en.svg)

<a id="fig-33-1"></a>

**Fig. 33.1** Human and agent responsibilities in a cross-department service (scene illustration)

Three unrecorded operational premises failed together during that transfer: reusing a repository-wide service account let Department B drafts cite special allowance attachments restricted to Department A; copying Department A's single-tier project-manager route missed Department B's cost-center owner sign-off; and informal pre-submission fixes by Department A's administrator never appeared in ticket logs. High interaction satisfaction and negative net organizational value can coexist unless data-domain scopes, approval roles, and informal correction labor are inventoried before replication.

### 33.1.4 Separate the value proposition from the implementation assumptions

The value proposition is to reduce the time employees spend finding policies and entering requests. It assumes that current knowledge is available, that permissions can be applied to the requesting principal, that drafts can be checked, and that the review burden is manageable. Each assumption needs observable evidence.

Keeping the value proposition separate from implementation assumptions helps teams diagnose what to change when a pilot underperforms. If employees repeatedly receive outdated allowance limits in drafts, the fault lies in the assumption that current knowledge is available, calling for document publication and index governance rather than abandoning drafting assistance. If knowledge and access controls work accurately yet employees save no time looking up policies or entering drafts, the value proposition itself fails for that task class; even when upstream drafting is faster, added review time can still erase the end-to-end net gain.

Satisfaction tells us that users like the interaction, not that total cost fell. Approval rates can also rise because employees steer difficult requests away from the assistant, especially in opt-in pilots. Staff quickly learn that the assistant handles routine, well-documented claims reliably while routing cross-department allocations, multi-currency conversions, or policy exceptions to legacy human channels.

Comparing approval rates on the assistant's curated subset against the historical all-request baseline mistakes an easier sample mix for system capability. Pilot evaluations need to record task complexity distribution, rejected and abandoned requests, and manual recovery hours, keeping escalated and abandoned cases in the denominator and stratifying comparisons against the original workflow by complexity.

Research on generative AI at work reports that gains can vary across workers and tasks. [1](#ref-33-1) Applying an average effect directly to another department's budget can miss differences in experience, knowledge quality, and workflow. Newer staff may gain more during policy lookup, whereas experienced specialists handling structured routine claims save less and can even slow down when auditing model prose. The worked example below uses explicit local assumptions rather than importing gain percentages from external studies.

### 33.1.5 Adoption concerns the entire service workflow

A request starts with an employee's need and proceeds through lookup, drafting, approval, submission, exception handling, and filing. The assistant may improve the first two working steps while the bottleneck lies in the approval queue. An evaluation that measures only generation speed can therefore mistake a local gain for an end-to-end improvement.

For each step, record the actor, inputs, authoritative data source, verifiable state transition, business decision, and outputs, marking where the assistant helps, where a person remains responsible, and where automatic execution is permitted. During project scoping, engineering teams should bring this end-to-end process inventory to design review instead of a chat prototype, naming who receives a task on missing or conflicting evidence and who holds authority to advance it so identity integration, cost accounting, and pilot acceptance share one concrete baseline.

Framing adoption around the complete service workflow also surfaces cross-system gaps early. Many deployments let an assistant draft tickets yet provide no return path for revisions after manager rejection, status updates after request cancellation, or quarterly audit sampling. Employees end up copying text manually between chat windows and legacy forms, leaving end-to-end cycle time unchanged while degrading data consistency. Exception and filing paths therefore belong inside the adoption scope alongside the main request path.

## 33.2 Enterprise use cases and value hypotheses

### 33.2.1 Knowledge assistants explain information with evidence

Knowledge use cases include policy lookup, product information, and internal technical questions. Documents are the inputs. Checkable explanations are the outputs and usually leave business state intact. The questioner and the knowledge owner assess evidence support, currency, and what happens when the assistant cannot answer.

Even a read-only answer can cross a department boundary or spread an obsolete rule to many employees. Establish version and access controls before broadening answer coverage. Assign knowledge gaps to an owner who can use no-answer statistics to improve the source material.

When an expense rule appears with slightly different wording in a corporate handbook, a regional addendum, and a departmental forum post, an assistant that fails to rank by effective date and authoritative tier can blend them into a fluent yet unenforceable hybrid rule. Knowledge owners should therefore establish source precedence before launch, designate which repositories carry policy authority versus background context, and configure mandatory escalation when authoritative clauses conflict.

For recurring, stable questions, a search page or structured FAQ may already suffice. An assistant can add value by synthesizing multiple sources, understanding everyday language, and explaining context. Compare it with current search. A baseline without search inflates the apparent gain.

Evaluations of knowledge pilots should track answer quality and access compliance on two independent dimensions. The quality dimension separates correct answers with citations, correct answers lacking citations, appropriate refusals on insufficient material, false refusals when material suffices, and incorrect or unsupported claims. The security dimension tracks unauthorized disclosures of restricted content independently, because a factually accurate answer can still violate access boundaries and must be gated separately.

Routing the no-answer queries recorded under the quality dimension into a weekly document maintenance queue lets the knowledge owner decide whether to update policy, clarify clauses, or tag queries as out of scope, then verify whether subsequent queries resolve against the updated revision so no-answer tracking drives corpus maintenance directly.

### 33.2.2 Service assistants help complete a business request

Service use cases include reset requests, travel tickets, and purchase drafts. Inputs include knowledge, user forms, and current business state. Outputs can be advice, a record pending approval, or a submitted ticket. Acceptance criteria must therefore reflect the required business postconditions.

A valid travel draft must carry the right expense category, budget code, travel dates, applicable allowance rule, and required attachments while respecting available budget balance. Passing schema validation confirms only structural syntax; it does not establish that an amount is accurate or that an expense reflects real business activity. Service process owners therefore evaluate outputs against business postconditions rather than prose fluency.

The transition from advice to action must be explicit. Generating a recommendation to create an accommodation request grants no creation permission. A user's confirmation may also be distinct from a manager's approval. Show the action's target, amount, basis, and approving role so people know what they are confirming.

If a confirmation prompt displays only a generic button asking whether to proceed, employees tend to click through without checking amounts or cost centers, reducing human verification to a rubber stamp. Well-structured service interfaces distinguish fields inferred by the model from fields populated by authoritative systems, directing attention to high-risk entries while marking the boundary between submitting a draft for review and executing an external write.

Service assistants often suit progressive authorization: start with read-only advice, add draft creation, then allow submission for specified categories once approval is in place. At each step, the business owner can compare rework, staff time and the consequences of errors with the original process. These measurements determine when a broader grant is justified. If draft corrections or policy attribution errors exceed their thresholds, the service remains in advisory or draft mode while the team improves knowledge retrieval and form checks.

### 33.2.3 Workflow assistants connect several stages

Workflow use cases span requests, approvals, fulfillment, and exceptions. They last longer and involve more roles. Task state must outlive the chat session. A task can pause for approval and must block subsequent action if approval is revoked.

A procurement or cross-department expense task can wait days for supervisor sign-off after the initiator has closed the chat window, during which time policies, budget balances, or approver roles can change. Storing task state in a business state machine decoupled from conversation sessions, together with current stage, open preconditions, and suspension reasons, enables reliable resumption and compliance verification.

Workflow automation often reduces handoffs and duplicate entry while complicating state, accountability, and exception handling. Centralizing service accounts inside an assistant leaves those workflow problems to be solved. Each cross-system action still needs authorization, idempotency, and a way to query its result.

When an executor sends a ticket-creation request and hits a client timeout, the timeout does not prove that ticket creation failed. Retrying immediately without an idempotency key and server-side deduplication or result lookup can produce duplicate requests if the first attempt already committed. Workflow assistants therefore follow the write semantics established in Chapters 12 and 13, separating intent, submission, confirmation, and outcome unknown while providing a human reconciliation path for unresolved tasks.

Select pilots with clear rules, queryable results, bounded actions, and a viable human handoff. A frequent process without an agreed definition of completion makes a poor first target. Table 33.1 links the permitted output of each use case to the person responsible for accepting it.

<a id="tab-33-1"></a>

**Table 33.1** Integration and acceptance for three use-case categories

| Category | Input systems | Permitted output | Final acceptance owner | Core measures |
| --- | --- | --- | --- | --- |
| Knowledge | Policy and terminology repositories | Evidence-backed explanation or insufficient material | Knowledge owner | Evidence support, freshness, unauthorized access |
| Service | Policies, forms, and tickets | Draft or restricted action after approval | Service process owner | Completion, rework, review time |
| Workflow | States across services and approval events | Multistage task with exception handoffs | End-to-end business owner | Cycle time, backlog, closure of responsibilities |

### 33.2.4 Define the pilot boundary

A pilot brief lists the users, task categories, allowed data domains and actions, exclusions, observation window, and exit conditions. Galaxy Services begins with ordinary expense requests and excludes payments, rulings on policy exceptions, and cross-company data.

Stating exclusions as concretely as inclusions prevents quiet scope drift during live operation. Galaxy Services excludes payments because disbursements represent irreversible cash outflows, and excludes policy-exception rulings because they lack enumerable criteria and depend on managerial discretion. Marking those boundaries explicitly gives the system clear escalation rules when users ask for special payouts or direct transfers instead of leaving the model to guess organizational intent.

The boundary makes costs and quality comparable. Adding tasks throughout a pilot can change metrics through the task mix itself. Record expansion cohorts and versions separately. Human handoffs for difficult tasks are workflow outcomes and stay in the denominator.

Observation windows should also align with business cycles. Expense submissions often cluster at month-end and quarter-end; observing only two quiet mid-month weeks misses peak queue pressure and period-boundary budget rules. Covering at least one complete accounting cycle in the pilot brief, while specifying when rule versions freeze and who signs the cycle evaluation, ensures that pilot measurements can support an expansion decision.

## 33.3 Integration with identity, data, and business systems

### 33.3.1 Identity and authorization answer different questions

Authentication establishes the requesting principal. Authorization determines what that principal can access or do in context. Single sign-on helps bind identity. Departmental permissions still need to be resolved independently. A person may have different roles in projects A and B, so check the current data domain and purpose.

For example, an employee who serves as an expense coordinator in Department A and as a regular contributor in Department B holds permissions conditioned on the active business domain and request purpose, not the union of all roles assigned to that employee. Resolving the active role set per request under least privilege prevents unintended privilege carryover across projects.

The agent service uses a stable principal ID and shows a display name. Tenant, department, role, and authorization version come from trusted identity context. A model-supplied string such as “administrator” conveys no privileges. When an anonymous session becomes authenticated, a matching name is insufficient to merge its history.

Conversation text, uploaded attachments, and retrieved passages are untrusted inputs and play no part in constructing principal identifiers or role claims. After authentication, trusted identity and authorization services issue a context carrying the stable principal ID, tenant scope, and authorization version for direct consumption by tool adapters and retrieval filters, exposing only authorized business data to the model.

### 33.3.2 Acting on behalf of a user or a service

A service account may have technical access to an index or ticket API, yet each request still has to be bounded to the current user's permitted actions. Replacing user context with a shared high-privilege service account avoids delegation plumbing at the cost of a classic confused-deputy vulnerability: downstream services see only the trusted assistant identity and cannot verify whether the initiating employee is allowed to read a departmental attachment or file a claim. Propagating both the real initiator and the intermediary service alongside the target resource lets downstream services enforce delegated scopes and local policies, blocking privilege amplification while keeping authorization decisions reconstructable.

Match token audience, scope, and lifetime to the purpose. OAuth security best current practice covers authorization flows and token protection, [2](#ref-33-2) including short lifetimes, audience validation, and restrictions against forwarding tokens across unrelated services to bound the impact scope of a leaked credential. A protocol scope answers only whether the caller may invoke the ticket-creation endpoint; it does not establish whether a 4,800-yuan cross-department travel claim has received manager approval, which still requires checking an explicit approval record.

Positioned between model output and business systems, the tool adapter enforces deterministic validation. It populates tenant ID, initiator ID, and approval reference directly from trusted identity context and ignores conflicting model-supplied parameters. Each logical write receives its own action-level idempotency key linked to the task ID, while retries reuse the original key. The target service deduplicates atomically inside its transaction and stores a queryable outcome; Chapters 12 and 13 discuss external actions and recovery, respectively.

### 33.3.3 Maintain data boundaries throughout processing

Data passes through retrieval, reranking, model inference, logs, and caches. Each stage can widen access. Permission to read the body of a policy can exclude sending its attachments to another service. Permission to use personal preferences need not extend to employee performance inference.

Enterprise access leaks often occur in derived copies and intermediate stages rather than inside the primary database. When a retrieval module feeds Department A's exception attachments alongside shared policy text into a reranker or assembles restricted passages into upstream model context, sensitive data may reach unauthorized inference services or be captured in diagnostic logs even if the final answer omits verbatim quotes. Data boundaries must therefore span the entire processing chain rather than relying on output-layer redaction.

For every flow, record the source domain, purpose, recipients, and retention. Apply both pre-retrieval filters and checks before returning results, and bind cached entries to the authorization version. Debug logs should usually retain passage IDs and decision outcomes. Retrieve full text through the access process when troubleshooting requires it. In Fig. 33.2, the same employee can read a policy and prepare a draft without permission to submit it. The business service receives the proposed write and the approval record through separate paths. It must verify that the approval covers this draft and that the delegation is still valid.

![Identity and delegation constrain retrieval and tool calls. The business service checks the proposed write and the approval for that draft version. Evidence references, approval and outcome enter the audit trail.](../../images/ch33/fig-33-02-enterprise-integration-en.svg)

<a id="fig-33-2"></a>

**Fig. 33.2** Identity, retrieval and approval in an enterprise application. The business service checks both the employee’s delegated authority and the approval for the submitted draft version. Dotted lines lead to the audit trail

Sustaining end-to-end data boundaries also requires encoding purpose constraints in infrastructure configuration. A shared cache keyed solely by a query-text hash allows Employee B submitting an identical query to hit a cached response built from Department A's exception clauses, and a semantic vector cache extends that exposure to similar phrasings. Sharing a data domain, policy tag, and authorization generation alone does not guarantee identical object-level access control lists; caches should therefore partition by principal or equivalent permission set, or verify authorization against the specific source objects and purpose underlying a cached entry before returning a hit. Raw troubleshooting contexts should be stored encrypted for minimal retention periods and accessed only through audited approval workflows.

### 33.3.4 Bind approval to a specific request

At minimum, approval records identify the applicant, target, amount, purpose, expiration, and approver. A change in amount or target calls for reassessing the original approval. Ask what a bare “yes” refers to before treating it as authorization.

In practice, claim details often undergo minor edits before and after review. If a system stores only a boolean flag indicating that a manager approved the task without binding that approval to a digest of the request fields, a post-approval edit changing an expense from 480 yuan to 1,480 yuan or swapping the payee could reuse prior sign-off on an unreviewed payload. Storing a canonical digest of key business fields inside the approval object and verifying that the submitted payload matches the approved digest confirms consistency between approved and submitted fields; preventing duplicate reuse of the same approval further requires tracking approval consumption state alongside action-level idempotency.

Galaxy Services distinguishes employee confirmation of a draft from manager approval. The employee validates the input, while the manager approves ordinary expense claims within the pilot boundary and policy-exception rulings route to manual handling as defined in Section 33.2.4. The executor submits only when both records are present within the permitted scope. Policy questions can still be answered while the ticket action waits.

Those two sign-offs carry distinct responsibilities and invalidation rules. Employee confirmation attests to factual accuracy; editing dates, amounts, or business justification requires fresh employee confirmation. Manager approval grants budget and policy authorization bounded by validity window, spending limit, and department scope.

At submission, the executor checks payload consistency and approval expiry independently: editing an amount or key business field causes a digest mismatch against the stored approval, whereas expiration invalidates the approval even when the digest matches, and failing either check returns the request to the approval queue. Checking both records at submission verifies presence rather than sequence; enforcing employee verification prior to manager review requires validating the employee confirmation and matching payload version on the state transition entering manager approval, while the executor checks both records and blocks submission without manager sign-off.

### 33.3.5 Apply revocation to requests in progress

A person can leave, transfer, lose a role, or have an approval invalidated between retrieval and submission. The executor should recheck authorization or its current version at submission so a long task cannot continue on stale permissions. Cache hits must also honor revocation.

For example, an employee can draft a claim in Department A during the morning after retrieving Department A's special attachment, transfer out of Department A at midday, and have a manager approve the request in the afternoon. If the system checked access only when the morning session opened, afternoon execution proceeds on stale authority. Permission governance therefore makes submission-time re-verification mandatory and defines whether an invalidated initiator or approver places the task into suspension or termination.

Protocols exist for token revocation and introspection. Implementation and propagation depend on the architecture. [3](#ref-33-3)[4](#ref-33-4) Define a measurable revocation deadline and verify that reads and submissions are denied once that deadline has elapsed.

Operational revocation spans three coordinated layers: the identity provider revoking grants or incrementing the authorization version, business services detecting the change through short-lived tokens paired with introspection or revocation event subscriptions, and local caches invalidating entries by authorization generation. Long-lived stateless signed tokens without status verification cannot block calls before expiration. An adoption plan should specify a risk-tiered revocation deadline and measure wall-clock elapsed time from revocation issuance until both reads and writes are denied during acceptance testing.

The example `Directory` uses an authorization generation to invalidate cache entries. Alice can initially read A, while Bob can read only B. After Alice's access is revoked, her next read is denied even if it previously hit the cache. This verifies local logic. Propagation latency at a real identity provider requires a separate measurement.

When moving from this local logic verification to production integration, platform teams also measure cumulative latency across directory synchronization, event broadcast, token cache refresh, and read-replica replication. For high-impact actions such as disbursement submissions or sensitive exports, the executor should bypass local caches and query authoritative authorization state directly to compress the revocation window toward real time; for low-impact read-only policy lookups, a brief caching window may be acceptable if formally approved by the business owner.

### 33.3.6 Audit and explainable handoffs

The audit trail connects principals, tasks, evidence versions, approvals, tool calls, business outcomes, and takeover through event identifiers linkable across services.

Missing correlation identifiers are a recurring obstacle in cross-system investigations: an identity service logs token issuance, a retrieval service logs document matches, a model gateway logs generation latency, and a ticketing system logs record insertion, each reporting success while auditors remain unable to determine which policy version and approval record justified a disputed ticket. Propagating task IDs, request IDs, and action-level idempotency keys across every component entry point is a prerequisite for end-to-end traceability.

W3C PROV distinguishes entities, activities, and agents. [5](#ref-33-5) A log of which service created a ticket helps trace provenance. Whether the approval was valid remains a separate question. Auditing and real-time authorization serve different purposes.

Decoupling provenance tracking from real-time gating also prevents teams from mistaking after-the-fact logs for preventive controls. Real-time authorization determines whether an action may proceed, whereas audit logs provide an independent record for post-hoc reconstruction and accountability; the two belong on separate write paths, with tamper-evident storage and scoped read access on audit records. Whenever a task transfers to a person, the system should assemble a handoff packet containing the task ID, request fields, cited policy versions, missing or conflicting approval conditions, and the status of all external calls already attempted so the receiver can continue without reading raw chat transcripts.

## 33.4 Organizational change and human-agent responsibilities

### 33.4.1 Map the original and target workflows

In the original process, employees search and fill out the request, managers approve it, and a service desk enters it. In the advisory process, the assistant retrieves evidence and drafts the request for the employee to check. Approval and entry stay in place. In post-approval action, the executor submits the approved request and the service desk handles exceptions.

Mapping original against target workflows should depict rework loops and waiting points alongside the ideal path. Under advisory operation, if employees distrust drafts and re-read source policies themselves, combined lookup and drafting time can exceed the baseline. Under post-approval action, routine service-desk entry disappears, yet three new operational steps emerge: pre-approval evidence version checks, post-timeout idempotency verification, and in-flight interception after revocation.

Automation reduces entry work and adds evidence checks, configuration maintenance, and exception investigation. Show the new work in the target workflow. Otherwise it can fall to the pilot administrator as an unsustainable informal responsibility.

In the baseline workflow, service-desk clerks typing data manually often spotted field contradictions or missing receipts and contacted applicants for fixes. Once post-approval execution removes routine manual entry, that informal quality check disappears with it. The target workflow must move those checks explicitly into form validation, employee confirmation, or manager review so automation does not open a gap in quality control.

### 33.4.2 Give each decision one accountable owner

In RACI, R means responsible for doing the work, A means accountable for its outcome, C means consulted, and I means informed. Accountability belongs to a position that can assume it, so the assistant cannot be A. Several people can collaborate, with a clear owner for each acceptance decision. For example, Table 33.2 uses R for the role performing an activity and A for the role accountable for it.

<a id="tab-33-2"></a>

**Table 33.2** Human-agent RACI at Galaxy Services

| Decision or activity | Employee | Manager | Service owner | Knowledge owner | Platform team | Assistant |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy of request details | A/R | I | I | — | — | Draft |
| Policy interpretation and revision | C | C | I | A/R | I | Retrieve and explain |
| Expense approval | C | A/R | I | C | — | Present evidence |
| Restricted ticket submission | I | I | A | C | R | Execute controlled call |
| Authorization integration and revocation | I | C | A | C | R | Run checks |
| Exception appeal and exit | C | C | A/R | C | C | Preserve handoff materials |

The assistant's execution is a technical function. The human RACI assignments still apply. When the manager is absent, use a formal delegation rule. The system cannot select a different approver merely to raise completion rates.

Single-point accountability prevents two patterns of responsibility dilution. In technical deflection, an erroneous ticket leaves the business unit blaming automated submission while the platform team cites existing configuration, leaving remediation unowned. In multi-party sign-off without closure, co-approvers lack a defined order or veto rule, slowing turnaround while leaving exceptions unassigned. Naming one accountable owner per activity in Table 33.2 alongside formal deputy chains keeps remediation assigned.

### 33.4.3 Train for judgment and takeover

Train users to inspect evidence, verify required fields, identify insufficient information, revoke actions, and hand off. Prompting alone can teach users to obtain fluent answers while leaving them unsure when to stop.

Faulty agent drafts often preserve fluent wording, making errors harder for staff to spot. Training exercises should incorporate real or constructed failure examples, such as citations to expired policy versions, mixed departmental allowance caps, omitted attachments, or vague approval remarks, so trainees practice recognizing boundaries and initiating human takeover rather than walking only through clean demonstrations.

Training varies by position. Employees validate inputs, managers examine approval targets, and the service desk handles duplicates and exceptions. Knowledge owners resolve policy conflicts, while platform teams monitor authorization and performance. Include training time and temporary staffing in adoption costs.

Training should also be scheduled as an ongoing cycle rather than a one-time onboarding session. Major policy updates, transitions from advisory assistance to post-approval action, and onboarding of new departments all shift verification criteria and exception patterns. Budgeting refresher hours, backfill capacity while experienced staff attend sessions, and playbook maintenance prevents teams from understating the true cost of organizational change.

### 33.4.4 Appeals, exit, and human service

An employee whose request was rejected needs to know whether it lacked permission or evidence or failed a business rule, and must have a usable appeal route. Employees must not have to persuade the model of the merits of their case before they can contact a human reviewer. A handoff includes the request, evidence, unresolved items, and actions already taken.

Separating rejection causes reduces unproductive appeals without leaking restricted data. For missing evidence, the interface can identify the receipt or date the applicant needs to supply. A rule-based denial should cite the applicable clause and version and explain how to request an exception. An access denial should identify the access restriction and offer a request or human inquiry channel without exposing restricted content.

Exit can mean abandoning one task, choosing the human channel, or ending the pilot. Existing tickets continue through the business process, and persisted tasks remain traceable. Assign owners to retain necessary records, stop new actions, and clean up data.

Keeping an accessible human channel open also serves as a practical safety valve. Organizations that retire legacy forms prematurely to boost adoption metrics risk halting routine operations whenever policies change abruptly or service degrades. Teams should rehearse exit procedures during the controlled pilot, confirming that disabling automated writes takes effect within the agreed window, pending approvals transfer cleanly back to service-desk queues, and retained audit records match privacy and compliance retention schedules.

### 33.4.5 Keep review from becoming the next bottleneck

A faster assistant may send more drafts to managers and grow the review queue. Measure queue time and active review separately. Two minutes of interaction can follow a much longer wait. When backlogs exceed the threshold, limit intake or return to advisory mode.

Accelerating upstream drafting does not expand downstream reviewer capacity per unit time. Lowering drafting friction can encourage employees to submit more borderline claims or send drafts in batches, pushing the arrival rate at the review queue toward or beyond the review service rate. Whenever arrival rate persists above service rate, backlogs grow without bound over time; even when average arrival stays slightly below service capacity, bursts and complex exceptions drive high-percentile waiting times.

Poor drafts also contribute to automation bias and reviewer fatigue. Sampling can supplement full review. Define sampling coverage, severity thresholds, and the conditions for reinstating full review in advance. Average accuracy on low-impact tasks is insufficient evidence for authorizing high-impact actions.

Reviewers facing steady streams of polished, similar drafts with occasional subtle defects tend to drift toward two failure modes: approving cases reflexively out of fatigue and letting violations pass, or distrusting drafts and re-reading entire source policies word by word, multiplying active review time.

Operational governance should establish explicit work-in-progress caps, priority tiers, and intake throttling for review queues. High-value or exception claims can route to dedicated specialist queues, automated routing of drafts can pause and revert to advisory mode once routine queue waits cross service-level thresholds, and high-risk violations detected during sampling should trigger automatic reinstatement of full review.

### 33.4.6 Account for hidden labor

A pilot administrator who spends two hours each day rephrasing queries, fixing classifications, and supplying missing approvals keeps ticket dashboards looking clean while staying invisible in model logs. Once deployment reaches five departments, one administrator cannot scale proportionally and suppressed errors surface at once. Recording weekly support hours by intervention cause before expansion shows which gaps belong in documentation or interface fixes and which require formal staffing.

If an expert rereads all relevant policies for every request, the assistant may save drafting time while leaving the bottleneck in place. Time four review activities separately: input validation, policy applicability, action authorization, and exceptions. Address the costliest step first.

Adoption can also shift staff performance incentives. When careful verification looks slower than clicking through, evaluating reviewers and applicants solely on daily submission volume encourages risky shortcuts. Service owners should record intercepted non-compliant drafts and timely human takeovers alongside completed valid claims so oversight and error recovery carry equivalent weight in performance reviews.

### 33.4.7 Represent departmental differences in configuration

Encode the policy exceptions, approval roles, and data scopes of A and B in controlled configuration. Give each entry an owner, version, and effective date. Run the relevant regressions after changes before expanding deployment.

Hard-coding departmental variations inside sprawling natural-language prompts quickly becomes unmanageable: rules from different units interact unpredictably, small wording tweaks disrupt previously working departments, and deterministic pre-submission checks become impossible. Representing data scopes, spending thresholds, approval chains, and exception clauses as structured configuration packages bound to named owners and effective intervals places changes under standard review, regression testing, and staged release.

Departments can reuse common policies, while exception attachments remain in their source domains. For a user involved in multiple departments, select a business domain for the current request and verify the approver against it. Membership in several departments does not remove purpose boundaries.

Record differences outside configuration as well. Department B may allocate only half a day to approvals, while A may already have structured forms. Set targets in light of these conditions even when the software is identical.

Before onboarding a second department, the service owner and local manager should complete a readiness checklist covering peak submission windows, approver availability hours, form field completeness, legacy pending-ticket migration, and local escalation contacts. Even when the software platform stays unchanged, those operational differences determine whether the unit should start in read-only advisory mode or proceed toward post-approval action.

## 33.5 From pilot to expansion: quality, cost, and gates

### 33.5.1 Original workflow, advisory assistance, and post-approval action

`Exp-33-01` reports a two-department authorization exercise, six cost scenarios, and five queue paths. Authorization assertions test program behavior. Cost and queue calculations use predefined scenario inputs.

Hold task categories and observation windows constant when comparing paths. Record end-to-end time, active labor, acceptance, rework, unauthorized access, and takeovers. Advisory assistance leaves final action with the original human process. Post-approval action adds controlled submission. Their returns and accountability costs can differ.

Random assignment or a phased crossover can reduce differences between staff and time periods. Where organizational rules preclude these designs, match tasks and state the limitations. Assign difficult tasks across paths and include failures to avoid making automation appear faster through exclusions.

The three-minute contrast in Section 33.1 illustrates adjustment for a common trend. The two-department scenario below has no before-and-after time records for treated and comparison groups and therefore provides no difference-in-differences identification evidence. Directory tests establish local access to attachments, and assumed labor times, acceptance rates, and risks yield break-even points; neither identifies how much time real adoption saved.

To obtain reviewable causal estimates in an actual enterprise rollout, consider the following proposed quasi-experimental pilot design (not executed in a live organization). Before launch, collect 4 to 8 weeks of baseline longitudinal records by department and week for comparable requests, measuring active drafting minutes, queue waiting minutes, active review minutes, rework counts, human takeover rates, and task-complexity shares to assess whether candidate treatment and comparison departments exhibit aligned pre-adoption trends.

When requests cannot be randomized within a department, a phased introduction offers a possible comparison. Department A adopts the system first. A similar Department B continues with the original process for at least one full accounting cycle before a decision on adoption. With only two departments, a difference-in-differences calculation provides a point estimate but little basis for conventional cluster-level inference. Throughout the window, record rollout dates, concurrent approval-rule revisions, staffing shifts, and any cross-department template sharing.

Reporting should present two distinct estimates: an analysis across all eligible assigned requests in the pilot department, including abandoned, rejected, and human-channel claims, and descriptive outcomes among assistant-completed requests, noting that self-selection bias prevents treating the latter as an unbiased causal estimate. If the comparison department borrows the new templates, it may already represent partial adoption, turning the contrast into full adoption versus partial adoption; the evaluation report should disclose observed spillover and bracket the estimate with sensitivity bounds.

### 33.5.2 Total cost and a worked example

Let `N` be monthly volume, `w` the hourly labor rate, and `t0` the minutes per request in the original workflow. With assistance, active handling, review, and expected rework take `ta, tr, p×tf` minutes, respectively. Let `F` be the monthly fixed cost. Monthly net savings are:

```text
Net savings = N × (t0 − ta − tr − p×tf) × w / 60 − F
```

That formula assumes a uniform hourly labor rate across roles, which is convenient for initial baseline sizing. In practice, applicants, approving managers, and exception specialists carry distinct labor rates. Let $t_{0,a}$ and $t_{0,r}$ denote baseline preparation and review minutes, and let $w_a$, $w_r$, and $w_f$ denote the hourly rates for operational handling, review, and rework resolution. A role-differentiated monthly net savings model takes the form

$$
\Pi(N) = \frac{N}{60}\Bigl[w_a\bigl(t_{0,a}-t_a\bigr) + w_r\bigl(t_{0,r}-t_r\bigr) - w_f\,p\,t_f\Bigr] - F(N).
\tag{33.3}
$$

In Equation (33.3), $F(N)$ is piecewise constant in volume and incorporates platform service fees, ongoing maintenance, an agreed provision for failures, and step increases for new domain integrations or added staffing once capacity limits are crossed. Baseline rework time is absorbed into $t_{0,a}$ and $t_{0,r}$ according to the role performing it, or added as a separate baseline term if an independent role handles rework.

Amortize one-time implementation and training over the adoption period and report cash and opportunity costs separately. Labor savings yield an economic return to the extent that staff time is reallocated or spending falls. Table 33.3 includes review and rework time under a uniform hourly rate assumption.

<a id="tab-33-3"></a>

**Table 33.3** Scenario assumptions and costs in yuan, with N=1000 and an hourly rate of 120 yuan

| Item | Original workflow | Advisory assistance | Post-approval action |
| --- | ---: | ---: | ---: |
| Handling minutes per request | 12 | 4 | 2 |
| Review minutes per request | Included in 12 | 2 | 2 |
| Rework probability × minutes | Included in 12 | 0.10×6 | 0.05×8 |
| Monthly labor cost | 24000 | 13200 | 8800 |
| Monthly service fees | 0 | 1200 | 1800 |
| Monthly maintenance | No incremental cost | 1800 | 2400 |
| Monthly provision for failures | No incremental cost | 1000 | 1600 |
| Monthly total cost | 24000 | 17200 | 14600 |
| Net savings against baseline | 0 | 6800 | 9400 |

The comparison measures incremental cost and omits shared fixed overhead. Count overhead savings only if the assisted process displaces that spending. The provisions for failures are scenario assumptions. Actual projects should estimate them from incident types, probabilities, and ranges of loss, with separate hard constraints for major risks rather than expecting a monthly reserve to offset an unauthorized write or improper disbursement.

### 33.5.3 Review time changes the decision

With 1000 requests per month, raising review time from 2 to 6 minutes takes advisory savings from 6800 to −1200 yuan and post-approval savings from 9400 to 1400 yuan. At 10 minutes both are negative, dropping to −9200 and −6600 yuan. At 200 requests and 2 minutes of review, savings are −1840 and −2760 yuan, respectively.

Two decision thresholds follow directly from the cost structure. Under a uniform hourly rate $w$, define unit net saving as $\Delta c(t_r) = (t_0 - t_a - t_r - p\,t_f)\,w / 60$; break-even volume against the baseline follows Equation (33.1). Comparing advisory assistance ($\text{adv}$) against post-approval action ($\text{act}$) when post-approval carries higher fixed cost and larger unit saving ($F_{\text{act}} > F_{\text{adv}}$ and $\Delta c_{\text{act}} > \Delta c_{\text{adv}}$), the smallest integer monthly volume at which post-approval total cost is no higher than advisory total cost is

$$
N_{\text{cross}} = \left\lceil \frac{F_{\text{act}} - F_{\text{adv}}}{\Delta c_{\text{act}} - \Delta c_{\text{adv}}} \right\rceil.
\tag{33.4}
$$

For a fixed monthly volume $N$, setting monthly net savings to zero yields the maximum tolerable review duration $t_r^*$ before a path turns unprofitable:

$$
t_r^* = t_0 - t_a - p\,t_f - \frac{60 F}{N w}.
\tag{33.5}
$$

Equations (33.1), (33.4), and (33.5) apply within a capacity interval where fixed cost remains constant. Under step fixed costs $F(N)$, engineers must solve for valid interior roots within each interval and also check every capacity-interval endpoint alongside the cost difference immediately before and after each step jump, because a fixed-cost step can skip across zero without producing an interior root and invert option rankings at the boundary.

Substituting Table 33.3 at $w = 120$ yuan per hour (2 yuan per minute) and 2 minutes of review shows that advisory assistance saves 5.4 minutes or 10.8 yuan per request against fixed costs of 4000 yuan, breaking even at $\lceil 4000 / 10.8 \rceil = 371$ requests per month. Post-approval action saves 7.6 minutes or 15.2 yuan per request against fixed costs of 5800 yuan, breaking even at $\lceil 5800 / 15.2 \rceil = 382$.

At the same review time, action after approval costs 1,800 yuan more per month in fixed charges but saves another 4.4 yuan per request. By Eq. (33.4), $1800 / 4.4 \approx 409.09$. At 400 requests both paths cost less than the original workflow, and advisory assistance is cheaper by 40 yuan. The ranking reverses at 410 requests, provided the fixed charges stay unchanged.

Now suppose that only the action path incurs another 1,000 yuan in monthly fees once volume exceeds 500. At 500 requests the action path saves 400 yuan relative to advisory assistance. At 501 it costs $1000 - 400 - 4.4 = 595.6$ yuan more. With no further fee changes, it regains the advantage at $\lceil 2800/4.4 \rceil = 637$ requests. A recommendation based solely on the first crossover would select the more expensive path throughout the interval from 501 to 636 requests.

Return to the original charges in Table 33.3. For $N=1000$ and $w=120$ yuan per hour, Eq. (33.5) converts fixed charges into $60F/(Nw)$ minutes per request, or 2.0 minutes for advisory assistance and 2.9 minutes for action after approval. Review times of $12-4-0.6-2.0=5.4$ minutes and $12-2-0.4-2.9=6.7$ minutes, respectively, would exhaust the savings.

The 410-request crossover also assumes identical review times across both paths. If direct ticket submission requires managers to spend at least 2.2 extra minutes checking permissions and amounts relative to advisory drafts, the 4.4-yuan unit advantage disappears and advisory assistance remains cheaper at every volume.

Switching to role-differentiated wages from Equation (33.3) shifts the outcome further. Using the next section's split of the 12-minute baseline into 8 minutes of preparation and 4 minutes of review, keep applicant and rework labor at 120 yuan per hour (2 yuan per minute) and set manager review at 240 yuan per hour (4 yuan per minute). Baseline unit labor cost becomes $8\times 2 + 4\times 4 = 32$ yuan.

At 1000 monthly requests and 6 minutes of review, advisory unit labor reaches $4\times 2 + 6\times 4 + 0.6\times 2 = 33.2$ yuan, pushing monthly net savings to $-5200$ yuan after 4000 yuan in fixed costs. Post-approval unit labor reaches $2\times 2 + 6\times 4 + 0.4\times 2 = 28.8$ yuan, flipping monthly net savings from $+1400$ yuan under uniform wages to $-2600$ yuan after 5800 yuan in fixed costs.

Fixed costs undermine low-volume cases, while longer review by higher-paid roles erases savings even at high volumes. Measuring actual incremental effort per role for the most sensitive inputs is therefore more informative than quoting a single return on investment.

### 33.5.4 A queue exercise for manual review

The exercise simulates 60 tasks arriving at 5-minute intervals with one reviewer. The original process assumes 8 minutes of preparation and 4 minutes of review. Advisory assistance takes 4 and 2 minutes. Post-approval action takes 2 and 2. These are constructed inputs from which the program calculates waiting and end-to-end times. This exercise assumes that upstream preparation runs in parallel across requests without competing for the reviewer and excludes rework loops.

A discrete-time recurrence characterizes this deterministic single-reviewer queue. Let $a$ be the arrival interval, $d$ the upstream preparation time, and $s$ the review service time. Task $k$ ($k = 1, \dots, K$) arrives at $A_k = (k-1)a$ and enters the review queue at $R_k = A_k + d$. Setting initial reviewer availability to $C_0 = 0$, review start time $S_k$, completion timestamp $C_k$, queue wait $W_k$, and end-to-end time $E_k$ satisfy

$$
S_k = \max(R_k, C_{k-1}), \quad C_k = S_k + s, \quad W_k = S_k - R_k, \quad E_k = C_k - A_k = d + W_k + s.
\tag{33.6}
$$

Define reviewer traffic intensity as $\rho = s / a$, which represents steady-state utilization when $\rho < 1$ and overload when $\rho > 1$. Whenever $s \le a$ (so $\rho \le 1$), the reviewer finishes each item no later than when the next becomes ready, giving $W_k = 0$ and $E_k = d + s$ for every task. Under normal review, traffic intensity equals $4/5 = 0.8$ for the original process and $2/5 = 0.4$ for both assisted paths; mean end-to-end times are 12, 6, and 4 minutes, review labor totals 240, 120, and 120 minutes, and no queue forms.

Whenever $s > a$ (so $\rho > 1$), the queue operates in sustained overload and each item consumes $s - a$ minutes beyond the arrival interval. Review start times advance linearly as $S_k = R_1 + (k-1)s$, yielding waiting time $W_k = (k-1)(s - a)$ for task $k$ and a batch mean wait across $K$ tasks of

$$
\bar{W} = \frac{1}{K}\sum_{k=1}^{K}(k-1)(s - a) = \frac{(K-1)(s - a)}{2}.
\tag{33.7}
$$

Raising review time to 6 minutes on both assisted paths pushes traffic intensity to $\rho = 6/5 = 1.2$. Substituting $K = 60$ into Equation (33.7) gives a mean wait of $(59\times 1)/2 = 29.5$ minutes on both paths, with mean end-to-end times of $4 + 29.5 + 6 = 39.5$ minutes for advisory assistance and $2 + 29.5 + 6 = 37.5$ minutes for post-approval action. The 60th advisory request arrives at minute 295 and finishes preparation at minute 299; with 59 minutes of accumulated lag from earlier items, review begins at minute 358, waiting 59 minutes and finishing at minute 364.

Peak queue length follows directly from the same recurrence. At minute 299 on the advisory path, task 60 enters the queue while task $j$ starts review at $S_j = 4 + 6(j-1)$. The condition $S_j > 299$ corresponds to $6(j-1) > 295$, or $j \ge 51$, meaning tasks 51 through 60 (10 items in total) are waiting concurrently, matching the reported peak backlog of 10. Post-approval action shows the same 10-item peak at minute 297.

One reviewer receives 12 requests per hour and can process only ten. Shortening preparation moves the start of the queue forward, leaving the gap of two requests per hour unchanged. Under the original charges and a uniform hourly rate, action after approval at six minutes of review still saves 1,400 yuan per 1,000 monthly requests. That monthly total is compatible with a mean wait of 29.5 minutes in the 60-request peak. A cost comparison alone cannot establish that the service can meet a deadline.

The deterministic model also gives a useful staffing check. If two reviewers alternately take requests as they become ready, each sees one every ten minutes and takes six minutes to finish it. The load per reviewer is $6/(2\times5)=0.6$ and no queue forms under this schedule. The calculation excludes breaks, exceptional cases and bursts. A pilot must record actual arrival and service times before using this staffing level as a commitment.

For a separate comparison, consider one reviewer with Poisson arrivals, independent exponential service times of mean $s$ and first-come, first-served scheduling. The stationary $M/M/1$ mean queue wait is $s\rho/(1-\rho)$ for $\rho<1$. At fixed $s$, increasing $\rho$ from 0.6 to 0.9 increases the mean from $1.5s$ to $9s$. This single-server result illustrates the effect of variability. Estimating delays for the two-reviewer service requires a two-server model or a replay of the actual queue.

### 33.5.5 Make each stage gate actionable

Discovery defines the problem, data ownership, and baseline. Offline validation checks evidence and access. Shadow operation produces results without taking business actions. A controlled pilot acts only on specified and approved requests. Expansion gradually adds users, departments, and task types (Fig. 33.3).

![Discovery, offline validation, shadow operation, and a controlled pilot precede expansion. Quality and total cost determine whether to expand, pause for repair and revalidation, or exit.](../../images/ch33/fig-33-03-adoption-stages-en.svg)

<a id="fig-33-3"></a>

**Fig. 33.3** Pilot, shadow operation, and controlled expansion

Each progression gate should bind to a named acceptance owner, a frozen sample definition, and measurable thresholds rather than informal team consensus. During offline validation, platform engineers and knowledge owners jointly verify departmental isolation and refusal on expired clauses. During shadow operation, teams compare assistant outputs against parallel human handling without executing external writes, measuring active review time, draft rework rates, and end-to-end audit correlation.

Example gates require that every action link to its approval and evidence, that there be zero unauthorized actions, that revocation tests pass, that review backlogs stay within agreed bounds, and that net savings remain positive after review and rework. The service owner sets quality thresholds based on task impact. Model self-evaluation cannot stand in for acceptance.

Pause affected write actions on unauthorized writes, unexplained duplicates, or missing critical audit records. If a cross-department read violation, cache leak, or isolation breach occurs, reverting to read-only advisory mode does not stop data leakage; teams must immediately isolate the affected data-access, cache, and question-answering paths while keeping manual channels open until root causes are fixed and regression checks pass under service-owner sign-off.

Pausing actions, halting expansion, and executing formal exit represent three distinct operational responses. When costs persistently deviate or staff workload becomes unacceptable, halt expansion by freezing current scope and redesigning the workflow; if the design remains unviable within agreed boundaries, initiate formal exit and archival procedures. Put stop conditions alongside expansion criteria so sunk costs cannot sustain a pilot indefinitely.

### 33.5.6 Validate again in each department

Reconfirm permissions, policy exceptions, staffing, task mix, and training in the second department. Technical interfaces may transfer. Access scopes need their own validation. Separate versions and metrics by cohort so a local fault can be rolled back without disrupting every department.

Treating cross-department rollout as a fresh bounded validation rather than routine account provisioning limits cross-unit failure spread. Before Department B goes live, run dedicated offline access tests and a short shadow phase to verify that Department B's exception attachments remain isolated from Department A's index and that Department B's managers can absorb the incoming draft rate.

Cohort-level version isolation works when faults are confined to Department B's configuration or workflow, allowing platform teams to revert Department B to advisory mode upon elevated returns or write faults without disrupting Department A. For cross-department read or cache isolation defects, however, isolating Department B alone is not automatically sufficient: if the flaw sits in a shared cache, common retrieval layer, or shared index filter, Department A may also be exposed, so isolation boundaries must match the actual affected infrastructure and exposure scope rather than assuming departmental isolation suffices.

Before expansion, informal experience should become explicit artifacts: the first department's pilot administrator and business representatives review every manually resolved exception to identify recurring handoffs and policy conflicts. Workflow gaps previously bypassed through informal coordination should enter configuration, interface guidance, or training standards before reaching a second department, showing what engineering can automate and what business roles must retain.

Which service can stay open while Department B is under investigation? Figure 33.4 traces the two workflows to the components they share. If only B’s approval workflow is faulty, A can continue to submit. If the same cache serves both departments without separating their records, even a read-only answer can disclose a restricted attachment. In that case the fallback must bypass the affected cache.

![A faulty approval workflow in B stops only B’s writes. A cache that mixes A and B affects reads in both departments. Both channels must bypass that cache until isolation is verified.](../../images/ch33/fig-33-04-isolation-scope-en.svg)

<a id="fig-33-4"></a>

**Fig. 33.4** Scope of service suspension. (a) A fault in department B’s approval workflow blocks writes in B alone. (b) A shared cache exposes both departments to the same fault. Requests from both must bypass the cache until isolation is verified

### 33.5.7 Evidence to collect before expansion

Prioritize inputs whose uncertainty is most likely to change the cost decision: review and rework time, the fraction of difficult tasks, maintenance frequency, and volume. Start with measures that can change the choice to proceed or stop.

Ordering data collection by decision sensitivity keeps pilot teams from producing bulky dashboards that do not inform action. Under Table 33.3's assumptions of 1,000 monthly requests at 120 yuan per hour, adding 2 minutes of review per request raises monthly labor cost by 4,000 yuan, exceeding the entire monthly service fee of either assisted path; in single-reviewer queues, peak arrival spacing and exception share affect delivery deadlines much more than average drafting speed. Service owners should identify parameters capable of crossing break-even or service-level boundaries and focus time-tracking and sampling effort there first.

Independent reviewers sample quality by task slice and record failure severity and reach. A serious access violation cannot be averaged away with correct routine responses. A large no-answer count can point to gaps in source documents and call for better material before any change to action permissions.

The expansion record should state differences in the new department, tests run, open issues, accountable owners, and the rollback path. Passing a gate applies to its agreed scope. Later changes require renewed validation.

Recomputing both departments at equal volume isolates workflow differences. Restoring expected volumes estimates budget impact. If rankings reverse with volume, recording the crossover range identifies which demand assumption most deserves validation during the pilot. When expected volume falls near the crossover band, starting with lower-fixed-cost advisory assistance for one accounting cycle lets real monthly volume and review duration stabilize before committing to the higher fixed costs of post-approval action.

## 33.6 Adoption decisions and organizational learning

### 33.6.1 A decision that reviewers can evaluate

A pilot and an expansion decision can reasonably point in opposite directions. With spare review capacity in A, faster drafting can bring delivery forward. With a saturated queue in B, the same improvement can shift waiting from applicants to supervisors. The business owner could continue use in A while deferring write access in B and measuring review backlog and rework under draft-only operation.

An auditable adoption decision should record four elements: who holds decision authority, which fixed observation window and metric definitions support the judgment, which exact actions are approved or deferred, and which quantitative conditions trigger review or revocation.

For example, the service owner can keep post-approval action active in Department A under two explicit triggers: high-percentile queue wait exceeding the bound for two consecutive weeks or any unauthorized write reverts the cohort to advisory mode, whereas any read-isolation breach immediately isolates affected data-access, cache, and question-answering paths. For Department B, enabling write access requires formal deputy approvers, complete exception documentation, and four consecutive weeks of draft-only operation below the critical review-time threshold.

Documenting differentiated departmental decisions also keeps enterprise adoption out of all-or-nothing debates. Task mix, approval bandwidth, and data governance maturity vary across business units; acknowledging those differences directs investment toward domains that meet both economic and turnaround targets while leaving deferred units with a measurable checklist for workflow readiness.

### 33.6.2 Connection to the capstone and governance

If approval wait causes most of the delay, adding a retrieval role is unlikely to clear the queue. If the dispute is whether policy evidence agrees with the approval scope, separating retrieval from verification has a business rationale. [Chapter 34](ch34_capstone_reference_architectures.md) uses expense requests to compare the placement of these responsibilities in different architectures.

Enterprise adoption choices also connect directly to production monitoring and change governance. The baseline metrics, alert tiers, and release rollback procedures in Chapter 30 supply the operational mechanisms behind this chapter's stage gates, revocation windows, and queue intake limits. When a business owner pauses write permissions or rolls back a department's cohort version, platform teams rely on unified release records and in-flight task tracking to downgrade safely without losing active tickets.

Adoption records should also feed back monthly into three existing governance reviews so observable gaps reach accountable human owners rather than authorizing models to rewrite policies automatically. Knowledge owners revise ambiguous clauses and retire expired attachments surfaced by frequent no-answer outcomes; service process owners update mandatory form checks, approval tiers, and delegation rules behind frequent exceptions; platform teams refine cache invalidation and cross-system reconciliation. Each approved rule or workflow update enters controlled versioning, offline regression, and monitored comparison.

### 33.6.3 Core concepts and limitations

**Delegated authorization** defines the principals and resources a service may act for. **Business approval** clears a particular request for submission. **Shadow operation** produces comparable results while leaving business state intact. **Total cost of ownership** includes service fees, manual review, rework, maintenance, and failure handling.

This chapter draws on three classes of existing evidence with distinct scopes and one proposed evaluation protocol. First, local deterministic logic tests verify that directory authorization generations invalidate cached reads after revocation, without measuring distributed propagation latency at a production identity provider. Second, explicitly parameterized cost calculations and deterministic queue exercises demonstrate how review time, role wage differences, step costs, and utilization thresholds shift option rankings, without serving as empirical enterprise return-on-investment measurements.

Third, external empirical literature illustrates heterogeneity in workplace gains across workers and tasks without transferring its percentage estimates into local budget projections. Separately, the phased rollout quasi-experimental protocol with a not-yet-treated comparison group in Section 33.5.1 is an unexecuted study design intended to provide an identifiable causal measurement framework for real-world deployments.

The identity directory, arrival interval, and labor times in this chapter come from a constructed two-department scenario. Real adoption requires fresh measurements of task mix, review capacity, service fees, live revocation latency, and incident loss, reviewed and signed by the responsible business owners before moving through pilot and expansion gates.

## References

<a id="fn:work"></a>
<a id="ref-33-1"></a>

[1] Brynjolfsson E, Li D, Raymond L R (2023) *Generative AI at Work*. NBER Working Paper 31161, first issued in 2023 and subsequently revised. [Working paper](https://www.nber.org/papers/w31161). Accessed 9 November 2026. We use the work setting and the heterogeneity of effects without importing its estimates into the scenario.

<a id="fn:oauth"></a>
<a id="ref-33-2"></a>

[2] Lodderstedt T, Bradley J, Labunets A, Fett D (2025) *Best Current Practice for OAuth 2.0 Security*. RFC 9700. [RFC](https://www.rfc-editor.org/rfc/rfc9700.html).

<a id="fn:revocation"></a>
<a id="ref-33-3"></a>

[3] Lodderstedt T (ed), Dronia S, Scurtescu M (2013) *OAuth 2.0 Token Revocation*. RFC 7009. [RFC](https://www.rfc-editor.org/rfc/rfc7009.html).

<a id="fn:introspection"></a>
<a id="ref-33-4"></a>

[4] Richer J (ed) (2015) *OAuth 2.0 Token Introspection*. RFC 7662. [RFC](https://www.rfc-editor.org/rfc/rfc7662.html).

<a id="fn:prov"></a>
<a id="ref-33-5"></a>

[5] Moreau L, Missier P (eds) (2013) *PROV-DM: The PROV Data Model*. W3C. [Recommendation](https://www.w3.org/TR/prov-dm/).

<a id="ref-33-6"></a>

[6] Callaway B, Sant’Anna P H C (2021) Difference-in-differences with multiple time periods. Journal of Econometrics 225(2):200–230. <https://doi.org/10.1016/j.jeconom.2020.12.001>.
