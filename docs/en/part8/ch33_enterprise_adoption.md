# Chapter 33: Enterprise Agent Systems and Practice Adoption

**Author:** Wang Ke

## Abstract

Enterprise adoption redistributes labor, cost and decision rights. This chapter examines knowledge, service and process applications through workflow boundaries and incremental cost, including identity, approval, audit and exit. A two-department model compares existing practice, advisory assistance and action after approval to identify conditions for expansion.

## Keywords

Enterprise integration · Delegated authorization · Human-agent collaboration · Change management · RACI · Total cost of ownership · Pilot acceptance

## 33.1 Organizational adoption and economies of scale

### 33.1.1 Process boundaries and displaced work

The unit of evaluation can be an operation, a complete business object or a department. Automated drafting can accelerate entry yet lengthen processing if downstream staff must verify every source. Adoption analysis follows a cohort from request to resolution, including withdrawal, rework and appeals. Counting only uncomplicated completions omits costly paths.

Processing time and waiting time can move in opposite directions. Central review can reduce specialist labor per case while batching increases delay. Minutes saved across many jobs may be difficult to convert into additional capacity. Labor estimates should identify the affected roles and whether they constrain throughput.

### 33.1.2 Fixed investment and break-even volume

Suppose monthly maintenance adds 6,000 currency units. Each eligible case saves five units while extra review and expected rework consume three. With equivalent quality and constant unit costs, 3,000 cases per month cover the investment. If review costs in another department erase the unit saving, higher volume cannot recover the investment.

Expansion often incurs step costs. A new data domain may require separate integration and audit. A saturated approval queue may require additional staff. The second department’s decision depends on incremental cost, excluding sunk common investment while accounting for the real cost of reusing platform capabilities.

Pilot savings depend on the comparator. Suppose mean handling time in department A falls from 30 to 22 minutes. In department B, without the agent, it falls from 28 to 23. A alone suggests an eight-minute saving. Under parallel trends without adoption, B’s five-minute reduction estimates the common change, leaving three minutes. Using this estimate increases the volume needed to recover fixed costs.

This difference-in-differences argument depends on identification assumptions. A simultaneous approval simplification in A or reuse of A’s generated templates by B compromises attribution. Multiple pre-pilot periods can reveal divergent trends but cannot prove parallel trends after adoption. Without a credible comparator, the observed change remains descriptive and cost estimates should show sensitivity to the assumed common trend.

### 33.1.3 A popular pilot meets a second department

**Case ID** `Case-33-01`

The fictional company Galaxy Services pilots a policy assistant in Department A. It retrieves expense rules and drafts requests. An administrator familiar with company policy checks each draft and creates the ticket. Users find information faster, so the project team copies the system to Department B.

B's employees cannot see A's exception attachments, and B assigns approval to a different role. A's administrator also performs corrections that the documented process omits. After replication, the assistant retrieves every attachment under a shared service account. B's manager keeps returning inapplicable requests, and manual review grows. Users still like the interaction, but the organization misses the expected savings.

This constructed case looks like a model misunderstanding one department. Its causes are data domains, approval chains, and hidden labor. Prompts and interfaces are easy to copy. The conditions under which they work, and the responsibilities they rely on, have to be modeled again.

![Departments A and B keep separate files around a shared service desk. The assistant prepares the request, and a person approves it and owns the decision.](../../images/ch33/fig-33-01-enterprise-office-scene-en.svg)

<a id="fig-33-1"></a>

**Fig. 33.1** Human and agent responsibilities in a cross-department service (scene illustration)

### 33.1.4 Separate the value proposition from the implementation assumptions

The value proposition is to reduce the time employees spend finding policies and entering requests. It assumes that current knowledge is available, that permissions can be applied to the requesting principal, that drafts can be checked, and that the review burden is manageable. Each assumption needs observable evidence.

Satisfaction tells us that users like the interaction. Total cost requires separate evidence. Approval rates can also rise because employees avoid difficult requests. Record the task mix, rejected and abandoned requests, and the time spent on manual recovery to explain differences between the pilot and the original workflow.

Research on generative AI at work reports that gains can vary across workers and tasks. [1](#ref-33-1) Applying an average effect directly to another department's budget can miss differences in experience, knowledge quality, and workflow. The worked example below uses explicit local assumptions for its cost estimates.

### 33.1.5 Adoption concerns the entire service workflow

A request starts with an employee's need and proceeds through lookup, drafting, approval, submission, exception handling, and filing. The assistant may improve the first two working steps while the bottleneck lies in the approval queue. Generation speed alone would then mistake a local gain for an end-to-end improvement.

For each step, record the actor, inputs, data access, business decision, and outputs. Mark where the assistant helps, where a person remains responsible, and where automatic execution is permitted. The resulting process map describes the service the organization is adopting.

## 33.2 Enterprise use cases and value hypotheses

### 33.2.1 Knowledge assistants explain information with evidence

Knowledge use cases include policy lookup, product information, and internal technical questions. Documents are the inputs. Checkable explanations are the outputs and usually leave business state intact. The questioner and the knowledge owner assess evidence support, currency, and what happens when the assistant cannot answer.

Even a read-only answer can cross a department boundary or spread an obsolete rule to many employees. Establish version and access controls before broadening answer coverage. Assign knowledge gaps to an owner who can use no-answer statistics to improve the source material.

For recurring, stable questions, a search page or structured FAQ may already suffice. An assistant can add value by synthesizing multiple sources, understanding everyday language, and explaining context. Compare it with current search. A baseline without search inflates the apparent gain.

### 33.2.2 Service assistants help complete a business request

Service use cases include reset requests, travel tickets, and purchase drafts. Inputs include knowledge, user forms, and current business state. Outputs can be advice, a record pending approval, or a submitted ticket. Acceptance criteria therefore approach business postconditions.

The transition from advice to action must be explicit. Generating a recommendation to create an accommodation request grants no creation permission. A user's confirmation may also be distinct from a manager's approval. Show the action's target, amount, basis, and approving role so people know what they are confirming.

Service assistants often suit progressive authorization. Start with read-only advice, add draft creation, then allow submission for specified categories once approval is in place. Compare each step with the original process and measure rework and human effort. The business owner decides when to broaden authorization.

### 33.2.3 Workflow assistants connect several stages

Workflow use cases span requests, approvals, fulfillment, and exceptions. They last longer and involve more roles. Task state must outlive the chat session. A task can pause for approval and must block subsequent action if approval is revoked.

Workflow automation often reduces handoffs and duplicate entry while complicating state, accountability, and exception handling. Centralizing service accounts inside an assistant leaves those workflow problems to be solved. Each cross-system action still needs authorization, idempotency, and a way to query its result.

Select pilots with clear rules, queryable results, bounded actions, and a viable human handoff. A frequent process without an agreed definition of completion makes a poor first target.

<a id="tab-33-1"></a>

**Table 33.1** Integration and acceptance for three use-case categories

| Category | Input systems | Permitted output | Final acceptance owner | Core measures |
| --- | --- | --- | --- | --- |
| Knowledge | Policy and terminology repositories | Evidence-backed explanation or insufficient material | Knowledge owner | Evidence support, freshness, unauthorized access |
| Service | Policies, forms, and tickets | Draft or restricted action after approval | Service process owner | Completion, rework, review time |
| Workflow | States across services and approval events | Multistage task with exception handoffs | End-to-end business owner | Cycle time, backlog, closure of responsibilities |

### 33.2.4 Define the pilot boundary

A pilot brief lists the users, task categories, allowed data domains and actions, exclusions, observation window, and exit conditions. Galaxy Services begins with ordinary expense requests and excludes payments, rulings on policy exceptions, and cross-company data.

The boundary makes costs and quality comparable. Adding tasks throughout a pilot can change metrics through the task mix itself. Record expansion cohorts and versions separately. Human handoffs for difficult tasks are workflow outcomes and stay in the denominator.

## 33.3 Integration with identity, data, and business systems

### 33.3.1 Identity and authorization answer different questions

Authentication establishes the requesting principal. Authorization determines what that principal can access or do in context. Single sign-on helps bind identity. Departmental permissions still need to be resolved independently. A person may have different roles in projects A and B, so check the current data domain and purpose.

The agent service uses a stable principal ID and shows a display name. Tenant, department, role, and authorization version come from trusted identity context. A model-supplied string such as “administrator” conveys no privileges. When an anonymous session becomes authenticated, a matching name is insufficient to merge its history.

### 33.3.2 Acting on behalf of a user or a service

A service account may have technical access to an index or ticket API. Each request still has to be limited to the current user's permitted actions. Retain the real initiator, the intermediary service, and the target resource so the authorization decision can be reconstructed.

Match token audience, scope, and lifetime to the purpose. OAuth security best current practice covers authorization flows and token protection. [2](#ref-33-2) Business approvals still apply. For example, a token that permits ticket creation confers no authority to approve an expense on the manager's behalf.

The tool adapter validates business fields and prevents arbitrary tenant selection or replacement of the approval record. Bind each action request to a task ID and idempotency key so retries do not create duplicate requests. Chapters 12 and 13 discuss external actions and recovery, respectively.

### 33.3.3 Maintain data boundaries throughout processing

Data passes through retrieval, reranking, model inference, logs, and caches. Each stage can widen access. Permission to read the body of a policy can exclude sending its attachments to another service. Permission to use personal preferences need not extend to employee performance inference.

For every flow, record the source domain, purpose, recipients, and retention. Apply both pre-retrieval filters and checks before returning results, and bind cached entries to the authorization version. Debug logs should usually retain passage IDs and decision outcomes. Retrieve full text through the access process when troubleshooting requires it.

![An employee's identity and permissions constrain the controller's knowledge access. A separate approval workflow gates business submission, and audit records link the principal to the outcome.](../../images/ch33/fig-33-02-enterprise-integration-en.svg)

<a id="fig-33-2"></a>

**Fig. 33.2** Enterprise integration of identity, knowledge, and business services

### 33.3.4 Bind approval to a specific request

At minimum, approval records identify the applicant, target, amount, purpose, expiration, and approver. A change in amount or target calls for reassessing the original approval. Ask what a bare “yes” refers to before treating it as authorization.

Galaxy Services distinguishes employee confirmation of a draft from manager approval. The employee validates the input. The manager approves the expense or business exception. The executor submits only when both are present. Policy questions can still be answered while the ticket action waits.

### 33.3.5 Apply revocation to requests in progress

A person can leave, transfer, lose a role, or have an approval invalidated between retrieval and submission. The executor should recheck authorization or its current version at submission so a long task cannot continue on stale permissions. Cache hits must also honor revocation.

Protocols exist for token revocation and introspection. Implementation and propagation depend on the architecture. [3](#ref-33-3)[4](#ref-33-4) Define a measurable revocation deadline and verify that reads and submissions are denied once that deadline has elapsed.

The example `Directory` uses an authorization generation to invalidate cache entries. Alice can initially read A, while Bob can read only B. After Alice's access is revoked, her next read is denied even if it previously hit the cache. This verifies local logic. Propagation latency at a real identity provider requires a separate measurement.

### 33.3.6 Audit and explainable handoffs

The audit trail connects principals, tasks, evidence versions, approvals, tool calls, business outcomes, and takeover. Correlate event IDs across services so that a single request can be reconstructed from their success messages.

W3C PROV distinguishes entities, activities, and agents. [5](#ref-33-5) A log of which service created a ticket helps trace provenance. Whether the approval was valid remains a separate question. Auditing and real-time authorization serve different purposes.

## 33.4 Organizational change and human-agent responsibilities

### 33.4.1 Map the original and target workflows

In the original process, employees search and fill out the request, managers approve it, and a service desk enters it. In the advisory process, the assistant retrieves evidence and drafts the request for the employee to check. Approval and entry stay in place. In post-approval action, the executor submits the approved request and the service desk handles exceptions.

Automation reduces entry work and adds evidence checks, configuration maintenance, and exception investigation. Show the new work in the target workflow. Otherwise it can fall to the pilot administrator as an unsustainable informal responsibility.

### 33.4.2 Give each decision one accountable owner

In RACI, R means responsible for doing the work, A means accountable for its outcome, C means consulted, and I means informed. Accountability belongs to a position that can assume it, so the assistant cannot be A. Several people can collaborate, with a clear owner for each acceptance decision.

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

### 33.4.3 Train for judgment and takeover

Train users to inspect evidence, verify required fields, identify insufficient information, revoke actions, and hand off. Prompting alone can teach users to obtain fluent answers while leaving them unsure when to stop.

Training varies by position. Employees validate inputs, managers examine approval targets, and the service desk handles duplicates and exceptions. Knowledge owners resolve policy conflicts, while platform teams monitor authorization and performance. Include training time and temporary staffing in adoption costs.

### 33.4.4 Appeals, exit, and human service

An employee whose request was rejected needs to know whether it lacked permission or evidence or failed a business rule, and must have a usable appeal route. Human contact should be available directly. A handoff includes the request, evidence, unresolved items, and actions already taken.

Exit can mean abandoning one task, choosing the human channel, or ending the pilot. Existing tickets continue through the business process, and persisted tasks remain traceable. Assign owners to retain necessary records, stop new actions, and clean up data.

### 33.4.5 Keep review from becoming the next bottleneck

A faster assistant may send more drafts to managers and grow the review queue. Measure queue time and active review separately. Two minutes of interaction can follow a much longer wait. When backlogs exceed the threshold, limit intake or return to advisory mode.

Poor drafts also contribute to automation bias and reviewer fatigue. Sampling can supplement full review. Define sampling coverage, severity thresholds, and the conditions for reinstating full review in advance. Average accuracy on low-impact tasks is insufficient evidence for authorizing high-impact actions.

### 33.4.6 Account for hidden labor

The pilot administrator may spend every day rephrasing questions, correcting classifications, supplying approvals, and explaining errors. This work improves the pilot and stays invisible in model logs. Before expansion, record what it entails and how long it takes. Determine what can be supported by documentation, interface design, or formal staffing.

If an expert rereads all relevant policies for every request, the assistant may save drafting time while leaving the bottleneck in place. Time four review activities separately: input validation, policy applicability, action authorization, and exceptions. Address the costliest step first.

Adoption can also change how staff performance is evaluated. A metric that makes careful verification look worse than clicking through will encourage unsafe behavior. Recognize takeovers and corrections as well as submissions.

### 33.4.7 Represent departmental differences in configuration

Encode the policy exceptions, approval roles, and data scopes of A and B in controlled configuration. Give each entry an owner, version, and effective date. Run the relevant regressions after changes before expanding deployment.

Departments can reuse common policies, while exception attachments remain in their source domains. For a user involved in multiple departments, select a business domain for the current request and verify the approver against it. Membership in several departments does not remove purpose boundaries.

Record differences outside configuration as well. Department B may allocate only half a day to approvals, while A may already have structured forms. Set targets in light of these conditions even when the software is identical.

## 33.5 From pilot to expansion: quality, cost, and gates

### 33.5.1 Original workflow, advisory assistance, and post-approval action

`Exp-33-01` reports a two-department authorization exercise, six cost scenarios, and five queue paths. Authorization assertions test program behavior. Cost and queue calculations use predefined scenario inputs.

Hold task categories and observation windows constant when comparing paths. Record end-to-end time, active labor, acceptance, rework, unauthorized access, and takeovers. Advisory assistance leaves final action with the original human process. Post-approval action adds controlled submission. Their returns and accountability costs can differ.

Random assignment or a phased crossover can reduce differences between staff and time periods. Where organizational rules preclude these designs, match tasks and state the limitations. Assign difficult tasks across paths and include failures to avoid making automation appear faster through exclusions.

The three-minute contrast in Section 33.1 illustrates adjustment for a common trend. The two-department scenario below has no before-and-after time records for treated and comparison groups. Directory tests establish access to attachments. Assumed labor times, acceptance rates and risks yield a break-even point. Neither establishes how much time adoption saved.

A field pilot could track handling, waiting and rework for comparable requests by department and week, alongside rollout dates, approval changes and template sharing. If the comparison department borrows the new templates, it may already represent partial adoption. The resulting contrast could then compare full adoption with partial adoption.

### 33.5.2 Total cost and a worked example

Let `N` be monthly volume, `w` the hourly labor rate, and `t0` the minutes per request in the original workflow. With assistance, active handling, review, and expected rework take `ta, tr, p×tf` minutes, respectively. Let `F` be the monthly fixed cost. Monthly net savings are:

```text
Net savings = N × (t0 − ta − tr − p×tf) × w / 60 − F
```

Include service fees, maintenance, and an agreed provision for failures in `F`. Amortize one-time implementation and training over the adoption period and report cash and opportunity costs separately. Labor savings yield an economic return to the extent that staff time is reallocated or spending falls.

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

The comparison measures incremental cost and omits shared fixed overhead. Count overhead savings only if the assisted process displaces that spending. The provisions for failures are scenario assumptions. Actual projects should estimate them from incident types, probabilities, and ranges of loss, with separate limits for major risks.

### 33.5.3 Review time changes the decision

With 1000 requests per month, raising review time from 2 to 6 minutes takes advisory savings from 6800 to −1200 yuan and post-approval savings from 9400 to 1400 yuan. At 10 minutes both are negative. At 200 requests and 2 minutes of review, savings are −1840 and −2760 yuan, respectively.

Fixed costs can make low-volume deployments uneconomic. Review time can erase savings even at high volumes. Measure new work for each role as well as model fees. The most sensitive inputs deserve evidence before the project team quotes a single return on investment.

With 2 minutes of review, advisory assistance saves 10.8 yuan per request before fixed costs of 4000 yuan, for a break-even volume of about 371 requests per month. Post-approval action saves 15.2 yuan per request before fixed costs of 5800 yuan, breaking even at about 382. Comparing the two, post-approval action incurs 1800 yuan more in fixed monthly costs and saves an additional 4.4 yuan per request. With the other inputs fixed, it becomes cheaper than advisory assistance at the 410th monthly request. At 400 requests both beat the baseline, and advisory assistance is still 40 yuan cheaper.

### 33.5.4 A queue exercise for manual review

The exercise simulates 60 tasks arriving at 5-minute intervals with one reviewer. The original process assumes 8 minutes of preparation and 4 minutes of review. Advisory assistance takes 4 and 2 minutes. Post-approval action takes 2 and 2. These are constructed inputs from which the program calculates waiting and completion times.

Under normal review, mean completion times are 12, 6, and 4 minutes. Review labor totals 240, 120, and 120 minutes, and no queue builds up. With review raised to 6 minutes on the two assisted paths, a task arrives every 5 minutes and takes 6 to review. Mean waiting time reaches 29.5 minutes on both paths, the queue peaks at 10 waiting tasks, and mean completion times reach 39.5 and 37.5 minutes, respectively.

Faster preparation does not resolve insufficient downstream capacity. These outputs come from a deterministic queue with specified arrival and service times. A real pilot should include variable arrivals, exceptions, breaks, and multiple reviewers before measuring tail latency and backlogs.

With one serial reviewer, 12 requests arrive each hour and only 10 can be reviewed. The backlog grows as long as the gap persists. The cross-over at 410 requests per month tells us which path is cheaper for the given times. If review takes longer, the cost assumptions and delivery deadlines both need reassessment.

The 60th advisory request arrives at minute 295 and is prepared at minute 299. Review takes 6 minutes, one longer than the arrival interval. This request therefore waits 59 minutes and finishes at minute 364. Even a path with positive net savings can miss its deadline. Before expansion, evaluate monthly labor and cash costs alongside peak wait and takeover capacity.

### 33.5.5 Make each stage gate actionable

Discovery defines the problem, data ownership, and baseline. Offline validation checks evidence and access. Shadow operation produces results without taking business actions. A controlled pilot acts only on specified and approved requests. Expansion gradually adds users, departments, and task types.

![Discovery, offline validation, shadow operation, and a controlled pilot precede expansion. Quality and total cost determine whether to expand, pause for repair and revalidation, or exit.](../../images/ch33/fig-33-03-adoption-stages-en.svg)

<a id="fig-33-3"></a>

**Fig. 33.3** Pilot, shadow operation, and controlled expansion

Example gates require that every action link to its approval and evidence, that there be zero unauthorized actions, that revocation tests pass, that review backlogs stay within agreed bounds, and that net savings remain positive after review and rework. The service owner sets quality thresholds based on task impact. Model self-evaluation cannot stand in for acceptance.

Pause actions on unauthorized access, unexplained duplicates, or missing critical audit records. Stop expanding when costs persistently deviate or staff workload becomes unacceptable, then redesign the workflow. Put stop conditions alongside expansion criteria so sunk costs cannot sustain a pilot indefinitely.

### 33.5.6 Validate again in each department

Reconfirm permissions, policy exceptions, staffing, task mix, and training in the second department. Technical interfaces may transfer. Access scopes need their own validation. Separate versions and metrics by cohort so a local fault can be rolled back without disrupting every department.

Make informal experience explicit by recording how the pilot administrator makes corrections, which questions consistently require a person, and which policies often conflict. Those dependencies show where engineering can help and what business roles must still own.

### 33.5.7 Evidence to collect before expansion

Prioritize inputs whose uncertainty is most likely to change the cost decision: review and rework time, the fraction of difficult tasks, maintenance frequency, and volume. Start with measures that can change the choice to proceed or stop.

Independent reviewers sample quality by task slice and record failure severity and reach. A serious access violation cannot be averaged away with correct routine responses. A large no-answer count can point to gaps in source documents and call for better material before any change to action permissions.

The expansion record should state differences in the new department, tests run, open issues, accountable resources, and the rollback path. Passing a gate applies to its agreed scope. Later changes require renewed validation.

Recomputing both departments at equal volume isolates workflow differences. Restoring expected volumes estimates budget impact. If rankings reverse with volume, recording the crossover range identifies which demand assumption most deserves validation during the pilot.

## 33.6 Adoption decisions and organizational learning

### 33.6.1 A decision that reviewers can evaluate

A pilot and an expansion decision can reasonably point in opposite directions. With spare review capacity in A, faster drafting can bring delivery forward. With a saturated queue in B, the same improvement can shift waiting from applicants to supervisors. The business owner could continue use in A while deferring write access in B and measuring review backlog and rework under draft-only operation.

### 33.6.2 Connection to the capstone and governance

If approval wait causes most of the delay, adding a retrieval role is unlikely to clear the queue. If the dispute is whether policy evidence agrees with the approval scope, separating retrieval from verification has a business rationale. [Chapter 34](ch34_capstone_reference_architectures.md) uses expense requests to compare the placement of these responsibilities in different architectures.

Adoption records should also inform knowledge maintenance. Frequent no-answer outcomes can signal incomplete policies. Frequent exceptions can indicate a workflow in need of revision. Organizational learning routes such observations to a decision process with accountable owners.

### 33.6.3 Core concepts and limitations

**Delegated authorization** defines the principals and resources a service may act for. **Business approval** clears a particular request for submission. **Shadow operation** produces comparable results while leaving business state intact. **Total cost of ownership** includes service fees, manual review, rework, maintenance, and failure handling.

The identity directory, arrival interval, and labor times in this chapter come from a constructed two-department scenario. Real adoption requires fresh measurements of task mix, review capacity, service fees, and incident loss before setting pilot gates.

## References

<a id="fn:work"></a>
<a id="ref-33-1"></a>

[1] Brynjolfsson, E., Li, D., and Raymond, L. R. *Generative AI at Work*. NBER Working Paper 31161, first issued in 2023 and subsequently revised. [Working paper](https://www.nber.org/papers/w31161), accessed 2026-11-09. We use the work setting and the heterogeneity of effects without importing its estimates into the scenario.

<a id="fn:oauth"></a>
<a id="ref-33-2"></a>

[2] Lodderstedt, T., Bradley, J., Labunets, A., and Fett, D. *Best Current Practice for OAuth 2.0 Security*. RFC 9700, 2025. [RFC](https://www.rfc-editor.org/rfc/rfc9700.html).

<a id="fn:revocation"></a>
<a id="ref-33-3"></a>

[3] Lodderstedt, T. (ed.), Dronia, S., and Scurtescu, M. *OAuth 2.0 Token Revocation*. RFC 7009, 2013. [RFC](https://www.rfc-editor.org/rfc/rfc7009.html).

<a id="fn:introspection"></a>
<a id="ref-33-4"></a>

[4] Richer, J. (ed.). *OAuth 2.0 Token Introspection*. RFC 7662, 2015. [RFC](https://www.rfc-editor.org/rfc/rfc7662.html).

<a id="fn:prov"></a>
<a id="ref-33-5"></a>

[5] Moreau, L., and Missier, P. (eds.). *PROV-DM: The PROV Data Model*. W3C, 2013. [Recommendation](https://www.w3.org/TR/prov-dm/).
